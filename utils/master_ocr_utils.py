import base64
import io
import json
import os
import re

import boto3
import fitz
import httpx
from botocore.config import Config as BotoConfig
from botocore.exceptions import NoCredentialsError, ReadTimeoutError
from dotenv import load_dotenv
from PIL import Image

from config import get_settings

# Load .env so credentials are present in os.environ before the Bedrock client
# is constructed. Existing environment variables win, so real deployments can
# inject configuration without a .env file.
load_dotenv()

BEDROCK_API_KEY_ENV = "AWS_BEARER_TOKEN_BEDROCK"

MAX_IMAGE_DIM = 1024          # longest side, keeps payload under Bedrock body limit
JPEG_QUALITY = 85
PDF_RENDER_DPI = 100


class ModelTimeout(Exception):
    """Raised when the vision model does not respond within the configured timeout."""


class SourceFetchError(Exception):
    """Raised when a source document could not be retrieved from its URL."""


class PageLimitExceeded(Exception):
    """Raised when a PDF has more pages than the configured maximum."""


class MasterOCR:
    """Schema-driven OCR extraction engine backed by a Bedrock vision model.

    The engine is document-type agnostic: callers pass an inline field schema
    describing what to extract. Extraction only — output validation lives in
    ``utils.validation``.
    """

    def __init__(self, region: str | None = None):
        settings = get_settings()

        # Two supported auth paths, in precedence order:
        #
        # 1. Bedrock API key (bearer token). botocore reads
        #    AWS_BEARER_TOKEN_BEDROCK and sends "Authorization: Bearer <token>"
        #    instead of signing with SigV4. Convenient for local development.
        # 2. The default boto3 credential chain, which on EC2 resolves the
        #    attached IAM instance role. This is the production path and means
        #    no long-lived secret ever lands on the instance.
        #
        # We do not hard-fail on a missing bearer token any more, because an
        # IAM role is the preferred deployment posture.
        api_key = os.getenv(BEDROCK_API_KEY_ENV)
        if api_key:
            # Re-assert into the process environment so the value is visible to
            # botocore even if it was only sourced from .env.
            os.environ[BEDROCK_API_KEY_ENV] = api_key

        self.settings = settings
        self.uses_bearer_token = bool(api_key)

        boto_config = BotoConfig(
            connect_timeout=settings.model_connect_timeout_seconds,
            read_timeout=settings.model_timeout_seconds,
            retries={"max_attempts": 2, "mode": "standard"},
        )

        self.client = boto3.client(
            service_name="bedrock-runtime",
            region_name=region or settings.aws_region,
            config=boto_config,
        )

        if not self.uses_bearer_token and self.client._request_signer._credentials is None:
            raise RuntimeError(
                "No AWS credentials could be resolved for bedrock-runtime. Either set "
                f"{BEDROCK_API_KEY_ENV} to a Bedrock API key for local development, or "
                "attach an IAM role with Bedrock invoke permissions to the instance."
            )

        self.model_id = settings.bedrock_model_id

    # =========================
    # PROMPT
    # =========================
    def _build_prompt(self, fields: list[str], schema: dict) -> str:
        # Auto / open-ended mode: no schema provided -> let the model decide
        # the structure and extract everything meaningful it can find.
        if not schema:
            return self._build_auto_prompt()

        instructions = self._render_fields(schema, indent=0)
        skeleton = self._render_skeleton(schema, indent=0)

        return f"""You are a document OCR extraction assistant.
Extract the requested information from the provided document/image and return \
it as structured JSON.

Fields to extract:
{instructions}

Expected JSON shape (structure only — fill in real values from the document):
{skeleton}

Rules:
- Return only raw JSON, no markdown, no explanation, no code fences.
- Use exactly the keys shown above and preserve the nested structure.
- Use null for any field you cannot find. Do not invent or guess values.
- For array fields, return every matching entry you find as list items.
- For enum fields, return one of the allowed values verbatim, else null.
"""

    def _build_auto_prompt(self) -> str:
        """Prompt used when the caller supplies no schema."""
        return """You are a document data extraction assistant.
No target schema was provided, so YOU decide the structure.

Read the provided document/image and extract ALL meaningful information into a
single well-structured JSON object.

Rules:
- Return ONLY raw JSON. No markdown, no code fences, no explanation.
- Choose clear, descriptive snake_case keys based on the document's content.
- Use nested objects to group related fields (e.g. a "vendor" or "buyer" block).
- Use arrays of objects for repeating rows (e.g. line items / tables).
- Capture every field, label, identifier, date and amount you can read.
- Keep values as they appear on the document; do not invent or guess.
- Use null for anything present as a label but with no readable value.
"""

    # ---- recursive field instructions ----
    def _render_fields(self, schema: dict, indent: int) -> str:
        pad = "  " * indent
        lines = []
        for name, spec in schema.items():
            spec = spec or {}
            lines.append(self._render_field(name, spec, pad))
            lines.extend(self._render_nested(spec, indent + 1))
        return "\n".join(lines)

    def _render_field(self, name: str, spec: dict, pad: str) -> str:
        ftype = spec.get("type", "string")
        desc = spec.get("description", name)
        annotations = [f"type: {ftype}"]
        if ftype == "enum":
            annotations.append("one of: " + ", ".join(str(v) for v in spec.get("values", [])))
        return f'{pad}- "{name}": {desc} ({"; ".join(annotations)})'

    def _render_nested(self, spec: dict, indent: int) -> list[str]:
        ftype = spec.get("type")
        pad = "  " * indent
        lines = []
        if ftype == "object":
            props = spec.get("properties") or {}
            if props:
                lines.append(f"{pad}(object with fields:)")
                lines.append(self._render_fields(props, indent))
        elif ftype == "array":
            items = spec.get("items") or {}
            item_type = items.get("type", "string")
            if item_type == "object":
                props = items.get("properties") or {}
                lines.append(f"{pad}(each list item is an object with fields:)")
                if props:
                    lines.append(self._render_fields(props, indent))
            else:
                lines.append(f"{pad}(each list item is a {item_type})")
        return lines

    # ---- recursive JSON skeleton ----
    def _render_skeleton(self, schema: dict, indent: int) -> str:
        pad = "  " * (indent + 1)
        close_pad = "  " * indent
        entries = [f'{pad}"{name}": {self._skeleton_value(spec or {}, indent + 1)}'
                   for name, spec in schema.items()]
        if not entries:
            return "{}"
        return "{\n" + ",\n".join(entries) + f"\n{close_pad}}}"

    def _skeleton_value(self, spec: dict, indent: int) -> str:
        ftype = spec.get("type", "string")
        if ftype == "object":
            props = spec.get("properties") or {}
            return self._render_skeleton(props, indent) if props else "{}"
        if ftype == "array":
            items = spec.get("items") or {}
            if items.get("type") == "object":
                props = items.get("properties") or {}
                inner = self._render_skeleton(props, indent + 1) if props else "{}"
                pad = "  " * (indent + 1)
                close_pad = "  " * indent
                return f"[\n{pad}{inner}\n{close_pad}]"
            return "[ ... ]"
        return "null"

    # =========================
    # SOURCE LOADING
    # =========================
    @staticmethod
    def _normalize_url(url: str) -> str:
        """Rewrite Google Drive share links into a direct-download URL.

        Handles the common share forms:
          - https://drive.google.com/file/d/<ID>/view?usp=sharing
          - https://drive.google.com/open?id=<ID>
          - https://drive.google.com/uc?...id=<ID>
        Other URLs are returned unchanged.
        """
        if "drive.google.com" not in url:
            return url
        file_id = None
        m = re.search(r"/file/d/([A-Za-z0-9_-]+)", url)
        if m:
            file_id = m.group(1)
        else:
            m = re.search(r"[?&]id=([A-Za-z0-9_-]+)", url)
            if m:
                file_id = m.group(1)
        if not file_id:
            return url
        return f"https://drive.google.com/uc?export=download&id={file_id}&confirm=t"

    def _fetch_url(self, url: str) -> tuple[bytes, str]:
        """Fetch a URL (following redirects) and return (raw_bytes, content_type).

        Handles the Google Drive large-file virus-scan interstitial by
        re-requesting with the confirmation token.
        """
        norm = self._normalize_url(url)
        timeout = self.settings.fetch_timeout_seconds
        try:
            with httpx.Client(follow_redirects=True, timeout=timeout) as client:
                resp = client.get(norm)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "")

                host = httpx.URL(norm).host or ""
                if "text/html" in content_type and "google.com" in host:
                    token = next(
                        (v for k, v in client.cookies.items() if k.startswith("download_warning")),
                        None,
                    )
                    if not token:
                        m = re.search(r"confirm=([0-9A-Za-z_\-]+)", resp.text)
                        token = m.group(1) if m else None
                    if token:
                        sep = "&" if "?" in norm else "?"
                        resp = client.get(f"{norm}{sep}confirm={token}")
                        resp.raise_for_status()
                        content_type = resp.headers.get("content-type", "")

                return resp.content, content_type
        except httpx.TimeoutException as e:
            raise SourceFetchError(
                f"Timed out after {timeout:.0f}s fetching the source document."
            ) from e
        except httpx.HTTPStatusError as e:
            raise SourceFetchError(
                f"Source URL returned HTTP {e.response.status_code}."
            ) from e
        except httpx.HTTPError as e:
            raise SourceFetchError(f"Could not fetch the source document: {e}") from e

    @staticmethod
    def _resolve_mime(content_type: str, url: str, raw: bytes) -> str:
        """Determine 'application/pdf' vs image.

        Order matters: content-type headers from object stores (e.g. S3) are
        often wrong/generic (seen: 'image/*' on real PDFs), so trust the actual
        bytes and the URL extension before the header.
        """
        # 1. Magic bytes are the most reliable signal (PDFs start with %PDF-)
        if raw[:5] == b"%PDF-":
            return "application/pdf"
        # 2. URL extension
        if url.split("?")[0].lower().endswith(".pdf"):
            return "application/pdf"
        # 3. Content-type header, only if it's a concrete image type
        ct = (content_type or "").split(";")[0].strip().lower()
        if ct == "application/pdf":
            return "application/pdf"
        if ct.startswith("image/") and ct != "image/*":
            return ct
        return "image/jpeg"

    def _load_source(self, source, source_type: str, mime: str | None) -> tuple[bytes, str]:
        """Resolve any source into (raw_bytes, mime)."""
        if source_type in ("image_url", "document_url"):
            raw, content_type = self._fetch_url(source)
            return raw, self._resolve_mime(content_type, source, raw)

        if source_type == "bytes":
            # Already-in-memory upload. There is no URL to inspect, so the
            # filename (passed via `mime` as a hint) and the magic bytes decide.
            if not isinstance(source, bytes | bytearray):
                raise ValueError("source must be bytes when source_type is 'bytes'")
            raw = bytes(source)
            return raw, self._resolve_mime(mime or "", "", raw)

        if source_type == "base64":
            data = source
            resolved_mime = mime
            # Support data URI form: data:<mime>;base64,<payload>
            if data.startswith("data:"):
                header, _, payload = data.partition(",")
                data = payload
                if not resolved_mime and ";" in header:
                    resolved_mime = header[len("data:"):header.index(";")]
            raw = base64.b64decode(data)
            return raw, resolved_mime or "image/jpeg"

        if source_type == "file":
            ext = os.path.splitext(source)[-1].lower()
            mime_map = {
                ".pdf": "application/pdf",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
            }
            with open(source, "rb") as f:
                raw = f.read()
            return raw, mime_map.get(ext, "image/jpeg")

        raise ValueError("source_type must be 'image_url', 'document_url', 'base64', or 'file'")

    def _compress_image(self, raw: bytes) -> str:
        """Resize + JPEG-compress an image and return base64."""
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = img.size
        if max(w, h) > MAX_IMAGE_DIM:
            scale = MAX_IMAGE_DIM / max(w, h)
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=JPEG_QUALITY)
        return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")

    def _parse_pages(self, pages: str, total: int) -> list[int]:
        """Convert a 1-indexed page spec ('all' / '2' / '1-3') into 0-indexed page numbers."""
        if not pages or pages == "all":
            return list(range(total))
        if "-" in pages:
            start, end = pages.split("-", 1)
            start_i = max(1, int(start))
            end_i = min(total, int(end))
            return [i - 1 for i in range(start_i, end_i + 1)]
        idx = int(pages) - 1
        return [idx] if 0 <= idx < total else []

    def _pdf_to_images(self, raw: bytes, pages: str, max_pages: int | None = None) -> list[str]:
        """Render selected PDF pages to base64 JPEGs.

        ``max_pages`` caps how many pages a single request may render, which
        bounds both latency and model spend. The cap applies to the number of
        pages actually selected, so a 200-page PDF with ``pages="3"`` is fine.
        """
        pdf = fitz.open(stream=raw, filetype="pdf")
        try:
            page_indices = self._parse_pages(pages, pdf.page_count)
            if max_pages is not None and len(page_indices) > max_pages:
                raise PageLimitExceeded(
                    f"This request would render {len(page_indices)} pages, but the limit is "
                    f"{max_pages}. Narrow the range with the 'pages' option, "
                    f'for example "1-{max_pages}".'
                )
            images = []
            for i in page_indices:
                pix = pdf[i].get_pixmap(dpi=PDF_RENDER_DPI)
                images.append(base64.standard_b64encode(pix.tobytes("jpeg")).decode("utf-8"))
            return images
        finally:
            pdf.close()

    # =========================
    # PROCESS
    # =========================
    def process(
        self,
        source,
        fields: list[str],
        source_type: str = "image_url",
        schema: dict = None,
        pages: str = "all",
        mime: str | None = None,
        model: str | None = None,
        return_usage: bool = False,
        max_pages: int | None = None,
    ) -> dict | tuple[dict, dict]:
        """Extract fields from a document.

        Returns the merged data dict. If ``return_usage`` is True, returns a
        ``(data, usage)`` tuple where usage aggregates token counts across all
        processed pages: ``{"input_tokens", "output_tokens", "total_tokens"}``.
        """
        schema = schema or {}
        prompt_text = self._build_prompt(fields, schema)
        model_id = model or self.model_id

        raw, resolved_mime = self._load_source(source, source_type, mime)

        # Resolve to a list of image payloads (multi-page PDFs -> one per page)
        if resolved_mime == "application/pdf":
            image_b64_list = self._pdf_to_images(raw, pages, max_pages=max_pages)
        else:
            image_b64_list = [self._compress_image(raw)]

        # Extract per image, merge (first non-null value across pages wins)
        merged: dict = {}
        usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        for b64 in image_b64_list:
            page_result, page_usage = self._invoke(b64, "image/jpeg", prompt_text, model_id)
            for k in usage:
                usage[k] += page_usage.get(k, 0)
            for k, v in page_result.items():
                if merged.get(k) is None and v is not None:
                    merged[k] = v

        for field in fields:
            merged.setdefault(field, None)

        if return_usage:
            return merged, usage
        return merged

    def _invoke(self, b64_data: str, mime: str, prompt_text: str, model_id: str) -> tuple[dict, dict]:
        """Send one image to the vision model; return (parsed_json, token_usage)."""
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64_data}"}},
                    {"type": "text", "text": prompt_text},
                ],
            }
        ]

        try:
            response = self.client.invoke_model(
                modelId=model_id,
                body=json.dumps({
                    "messages": messages,
                    "max_tokens": 8192,   # hard limit for this model
                    "temperature": 0.0,
                }),
                contentType="application/json",
                accept="application/json",
            )
        except ReadTimeoutError as e:
            raise ModelTimeout(
                f"The vision model did not respond within "
                f"{self.settings.model_timeout_seconds:.0f}s."
            ) from e
        except NoCredentialsError as e:
            raise RuntimeError(
                "AWS credentials are no longer resolvable for bedrock-runtime."
            ) from e

        body = json.loads(response["body"].read())

        # Qwen VL on Bedrock returns an OpenAI-style response envelope
        raw = body["choices"][0]["message"]["content"].strip()

        # Token usage (OpenAI-style keys); map to input/output/total
        u = body.get("usage") or {}
        usage = {
            "input_tokens": u.get("prompt_tokens", 0) or 0,
            "output_tokens": u.get("completion_tokens", 0) or 0,
            "total_tokens": u.get("total_tokens", 0) or 0,
        }
        if not usage["total_tokens"]:
            usage["total_tokens"] = usage["input_tokens"] + usage["output_tokens"]

        # Strip markdown fences if the model wraps output
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        return json.loads(raw), usage
