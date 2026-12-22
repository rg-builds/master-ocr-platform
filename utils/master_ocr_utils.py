import base64
import io
import json
import logging
import os
import re
import time

import boto3
import fitz
import httpx
from botocore.config import Config as BotoConfig
from botocore.exceptions import NoCredentialsError, ReadTimeoutError
from dotenv import load_dotenv
from PIL import Image

from config import get_settings

# Load .env so credentials are present in os.environ before the model client
# is constructed. Existing environment variables win, so real deployments can
# inject configuration without a .env file.
load_dotenv()

logger = logging.getLogger("master-ocr.engine")

BEDROCK_API_KEY_ENV = "AWS_BEARER_TOKEN_BEDROCK"
OPENAI_API_KEY_ENV = "OPENAI_API_KEY"

MAX_IMAGE_DIM = 1024          # longest side, keeps payload under Bedrock body limit
JPEG_QUALITY = 85
# Photos smaller than this on their long side are flagged: small print turns to
# mush and the model starts guessing. (A WhatsApp photo is ~1600px.)
LOW_RES_LONG_SIDE = 1000
# Reserved key the model fills in alongside the requested fields; process()
# removes it from the data and turns it into a "hard_to_read" notice.
HARD_TO_READ_KEY = "_hard_to_read"
PDF_RENDER_DPI = 100
MAX_OUTPUT_TOKENS = 8192

# OpenAI statuses worth one more try: rate limited, or a transient server error.
_OPENAI_RETRY_STATUSES = {429, 500, 502, 503, 504}
_OPENAI_MAX_ATTEMPTS = 2


class ModelTimeout(Exception):
    """Raised when the vision model does not respond within the configured timeout."""


class ModelProviderError(Exception):
    """Raised when the model provider rejects or fails a request (bad key, quota, outage)."""


class ModelNotAllowed(ValueError):
    """Raised when a caller asks for a model that is not on the allowlist."""


class SourceFetchError(Exception):
    """Raised when a source document could not be retrieved from its URL."""


class PageLimitExceeded(Exception):
    """Raised when a PDF has more pages than the configured maximum."""


class MasterOCR:
    """Schema-driven OCR extraction engine backed by a vision model.

    The model comes from OpenAI (the default) or Amazon Bedrock, chosen by
    ``MASTER_OCR_PROVIDER``. The engine is document-type agnostic: callers pass
    an inline field schema describing what to extract. Extraction only — output
    validation lives in ``utils.validation``.
    """

    def __init__(self, region: str | None = None):
        settings = get_settings()
        self.settings = settings
        self.provider = settings.provider
        self.model_id = settings.model_id
        self.allowed_models = frozenset((settings.model_id, *settings.allowed_models))

        if self.provider == "openai":
            self._init_openai(settings)
        else:
            self._init_bedrock(settings, region)

    def _init_openai(self, settings) -> None:
        api_key = os.getenv(OPENAI_API_KEY_ENV)
        if not api_key:
            raise RuntimeError(
                f"MASTER_OCR_PROVIDER is 'openai' but {OPENAI_API_KEY_ENV} is not set."
            )
        self.uses_bearer_token = False
        self.client = httpx.Client(
            base_url=settings.openai_base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(
                settings.model_timeout_seconds,
                connect=settings.model_connect_timeout_seconds,
            ),
        )

    def _init_bedrock(self, settings, region: str | None) -> None:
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

    # =========================
    # PROMPT
    # =========================
    # Appended to both prompts. The model is most tempted to guess on blurry or
    # tiny text, and a confident wrong value is worse than an empty one.
    _READING_RULES = f"""- Read only what is printed or written on the document, in whatever language or
  script it uses. Never fill in a value from general knowledge, or guess one
  from a logo, layout or language (for example, do not name a company you
  cannot actually read on the page).
- If a particular value is too small, blurry, faded or cut off to read with
  confidence, use null for it rather than a best guess.
- Also include the key "{HARD_TO_READ_KEY}": true only if you could not confidently read
  most of the document's key details (who issued it, its number, date and
  amounts), otherwise false. Dense or small print that you can still read is
  not hard to read.
"""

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
{self._READING_RULES}"""

    def _build_auto_prompt(self) -> str:
        """Prompt used when the caller supplies no schema."""
        return """You are a document data extraction assistant.
No target schema was provided, so YOU decide the structure.

Read the provided document/image and extract ALL meaningful information into a
single well-structured JSON object.

Rules:
- Return ONLY raw JSON. No markdown, no code fences, no explanation.
- The first key is always "document_type": a short label for what this is
  (e.g. "invoice", "passport", "bank_statement", "receipt", "letter").
- Choose clear, descriptive snake_case keys based on the document's content.
- Use nested objects to group related fields (e.g. a "vendor" or "buyer" block).
- Use arrays of objects for repeating rows (e.g. line items / tables).
- Capture every field, label, identifier, date and amount you can read.
- Keep values as they appear on the document; do not invent or guess.
- Use null for anything present as a label but with no readable value.
- If the image is not a document or has no readable text, return only
  {"document_type": "<what the image shows>", "text_found": false}.
""" + self._READING_RULES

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

    @staticmethod
    def _low_resolution_notice(raw: bytes) -> dict | None:
        """A notice if the image is too small to read small print reliably."""
        try:
            w, h = Image.open(io.BytesIO(raw)).size
        except Exception:  # unreadable images fail later, with a clearer error
            return None
        if max(w, h) >= LOW_RES_LONG_SIDE:
            return None
        return {
            "code": "low_resolution",
            "message": (
                f"This image is only {w}\u00d7{h} pixels, so small print may be misread. "
                f"Upload the original photo or scan ({LOW_RES_LONG_SIDE} pixels or more "
                f"on the long side)."
            ),
        }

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
        notices: list[dict] | None = None,
    ) -> dict | tuple[dict, dict]:
        """Extract fields from a document.

        Returns the merged data dict. If ``return_usage`` is True, returns a
        ``(data, usage)`` tuple where usage aggregates token counts across all
        processed pages: ``{"input_tokens", "output_tokens", "total_tokens"}``.

        If ``notices`` is a list, reading-quality notices are appended to it as
        ``{"code", "message"}`` dicts: ``low_resolution`` for a small image, and
        ``hard_to_read`` when the model reports that much of the text is
        illegible. Either means the values need checking against the document.
        """
        schema = schema or {}
        prompt_text = self._build_prompt(fields, schema)
        model_id = self._resolve_model(model)

        raw, resolved_mime = self._load_source(source, source_type, mime)

        # Resolve to a list of image payloads (multi-page PDFs -> one per page)
        if resolved_mime == "application/pdf":
            image_b64_list = self._pdf_to_images(raw, pages, max_pages=max_pages)
        else:
            image_b64_list = [self._compress_image(raw)]
            if notices is not None:
                low_res = self._low_resolution_notice(raw)
                if low_res:
                    notices.append(low_res)

        # Extract per image, merge (first non-null value across pages wins)
        merged: dict = {}
        usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        hard_to_read = False
        for b64 in image_b64_list:
            page_result, page_usage = self._invoke(b64, "image/jpeg", prompt_text, model_id)
            for k in usage:
                usage[k] += page_usage.get(k, 0)
            if isinstance(page_result, dict):
                flag = page_result.pop(HARD_TO_READ_KEY, False)
                hard_to_read = hard_to_read or flag is True or str(flag).lower() == "true"
            for k, v in page_result.items():
                if merged.get(k) is None and v is not None:
                    merged[k] = v

        for field in fields:
            merged.setdefault(field, None)

        if hard_to_read and notices is not None:
            notices.append({
                "code": "hard_to_read",
                "message": (
                    "Much of this document is too small, blurry or faded to read with "
                    "confidence. Check every value against the document, or upload a "
                    "clearer copy."
                ),
            })

        if return_usage:
            return merged, usage
        return merged

    def _resolve_model(self, requested: str | None) -> str:
        """Return the model to use, refusing anything not on the allowlist."""
        if not requested:
            return self.model_id
        allowed = getattr(self, "allowed_models", None) or {self.model_id}
        if requested not in allowed:
            raise ModelNotAllowed(
                f"Model '{requested}' is not allowed. Allowed: {', '.join(sorted(allowed))}."
            )
        return requested

    @staticmethod
    def _messages(b64_data: str, mime: str, prompt_text: str, detail: str | None = None) -> list[dict]:
        image_url: dict = {"url": f"data:{mime};base64,{b64_data}"}
        if detail:
            image_url["detail"] = detail
        return [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": image_url},
                    {"type": "text", "text": prompt_text},
                ],
            }
        ]

    def _invoke(self, b64_data: str, mime: str, prompt_text: str, model_id: str) -> tuple[dict, dict]:
        """Send one image to the vision model; return (parsed_json, token_usage)."""
        if self.provider == "openai":
            body = self._invoke_openai(b64_data, mime, prompt_text, model_id)
        else:
            body = self._invoke_bedrock(b64_data, mime, prompt_text, model_id)
        return self._parse_response(body)

    def _invoke_openai(self, b64_data: str, mime: str, prompt_text: str, model_id: str) -> dict:
        """Call OpenAI Chat Completions and return the decoded response body."""
        payload = {
            "model": model_id,
            # "high" detail keeps small print legible, which matters for OCR.
            "messages": self._messages(b64_data, mime, prompt_text, detail="high"),
            # Newer OpenAI models take max_completion_tokens (not max_tokens) and
            # only the default temperature, so temperature is left unset.
            "max_completion_tokens": MAX_OUTPUT_TOKENS,
            # The prompt already asks for raw JSON; this makes it a guarantee.
            "response_format": {"type": "json_object"},
        }
        for attempt in range(1, _OPENAI_MAX_ATTEMPTS + 1):
            try:
                resp = self.client.post("/chat/completions", json=payload)
            except httpx.TimeoutException as e:
                raise ModelTimeout(
                    f"The vision model did not respond within "
                    f"{self.settings.model_timeout_seconds:.0f}s."
                ) from e
            except httpx.HTTPError as e:
                raise ModelProviderError(f"Could not reach the model provider: {type(e).__name__}") from e

            if resp.status_code < 400:
                return resp.json()
            if resp.status_code in _OPENAI_RETRY_STATUSES and attempt < _OPENAI_MAX_ATTEMPTS:
                time.sleep(min(float(resp.headers.get("retry-after", 1) or 1), 5.0))
                continue
            raise ModelProviderError(self._openai_error_message(resp))
        raise ModelProviderError("The model provider did not return a response.")  # pragma: no cover

    @staticmethod
    def _openai_error_message(resp: httpx.Response) -> str:
        """Short, safe description of an OpenAI error (never includes the API key)."""
        try:
            err = resp.json().get("error") or {}
            detail = err.get("code") or err.get("type") or ""
            message = err.get("message") or ""
        except ValueError:
            detail, message = "", ""
        logger.warning("OpenAI returned HTTP %s (%s): %s", resp.status_code, detail, message[:300])
        text = f"The model provider returned HTTP {resp.status_code}"
        return f"{text} ({detail})." if detail else f"{text}."

    def _invoke_bedrock(self, b64_data: str, mime: str, prompt_text: str, model_id: str) -> dict:
        """Call Bedrock InvokeModel and return the decoded response body."""
        try:
            response = self.client.invoke_model(
                modelId=model_id,
                body=json.dumps({
                    "messages": self._messages(b64_data, mime, prompt_text),
                    "max_tokens": MAX_OUTPUT_TOKENS,   # hard limit for this model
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
        # Qwen VL on Bedrock returns an OpenAI-style response envelope.
        return json.loads(response["body"].read())

    @staticmethod
    def _parse_response(body: dict) -> tuple[dict, dict]:
        """Turn an OpenAI-style response envelope into (parsed_json, token_usage)."""
        choice = body["choices"][0]
        raw = (choice["message"].get("content") or "").strip()
        if not raw and choice.get("finish_reason") == "length":
            raise ModelProviderError(
                "The model ran out of output tokens before writing any JSON."
            )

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
