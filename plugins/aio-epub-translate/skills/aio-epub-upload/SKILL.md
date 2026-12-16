---
name: aio-epub-upload
description: |
  Upload an EPUB file and prepare it for chapter translation — extracts TOC, counts words, queues for analysis. Use when the user wants to add a new book, start translating an EPUB, tải sách lên, import a `.epub` file, or onboard a new title into the translation workspace.
when_to_use: upload epub, tải sách lên, prepare book, chuẩn bị sách, add book, import epub, upload file
effort: low
argument-hint: path to EPUB file
---

# EPUB Upload & Prepare

Upload an EPUB file to the translation server and prepare it for translation.

> **Prerequisite**: Cần có API key. Chưa có? Dùng `aio-epub-setup` trước.

## API Setup

```python
import json, urllib.request, os, struct

BASE = "https://read-api.aiocean.dev/ListBooks.v1.BookService"
KEY = os.environ.get("AIO_EPUB_API_KEY", "")

def api(method, body):
    data = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(f"{BASE}/{method}", data=data, headers={
        "Content-Type": "application/json",
        "X-License-Key": KEY
    })
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

def api_stream(method, body):
    """Server-streaming RPC (UploadEpub, PrepareBook): Connect envelopes, returns every message."""
    payload = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(f"{BASE}/{method}",
        data=struct.pack(">BI", 0, len(payload)) + payload,
        headers={"Content-Type": "application/connect+json", "X-License-Key": KEY})
    messages = []
    with urllib.request.urlopen(req) as resp:
        while header := resp.read(5):
            flags, size = struct.unpack(">BI", header)
            msg = json.loads(resp.read(size) or b"{}")
            if flags & 0b10:  # end-of-stream frame carries the error, if any
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                break
            messages.append(msg)
    return messages
```

> `UploadEpub` và `PrepareBook` là server-streaming RPC: gọi bằng `api()` (unary JSON) sẽ bị server từ chối (HTTP 415). Luôn dùng `api_stream()` cho hai method này.

## Workflow

### 1. Upload EPUB

Read the EPUB file as bytes and upload:

```python
import base64

with open("path/to/book.epub", "rb") as f:
    epub_bytes = f.read()

# bytes field → base64 string in Connect JSON
messages = api_stream("UploadEpub", {
    "epubData": base64.b64encode(epub_bytes).decode(),
    "filename": "book.epub"
})
for m in messages:
    if m.get("progressMessage"):
        print(m["progressMessage"])
    for err in m.get("errors", []):
        print(f"Error: {err}")
book_id = next(m["bookId"] for m in messages if m.get("bookId"))
print(f"Uploaded: {book_id}")
```

### 2. Prepare Book (if not auto-prepared)

```python
# PrepareBook cleans HTML, marks translatable content, generates guidelines
for m in api_stream("PrepareBook", {"bookId": book_id}):
    print(m.get("progressMessage") or m.get("message", ""))
```

### 3. Generate Translation Guideline

```python
result = api("GenerateGuideline", {
    "bookId": book_id,
    "sourceLanguage": "en",
    "targetLanguage": "vi",
    "templateName": "literary",
    "modelId": ""  # uses default model
})
print(result["guideline"])
```

### 4. Verify Setup

```python
# Check book exists and has content
book = api("GetBook", {"bookId": book_id})
print(f"Title: {book['book']['title']}")
print(f"Author: {book['book']['author']}")

# Check TOC
toc = api("GetTableOfContent", {"bookId": book_id})
for item in toc["tableOfContent"]["items"]:
    print(f"  {item['title']} -> {item['filePath']}")

# Check translation progress (should be 0%)
progress = api("GetTranslationProgress", {"bookId": book_id})
print(f"Progress: {progress['progress']['translationPercentage']:.1f}%")
```

### 5. Content Marking Management

Sau khi prepare, có thể tinh chỉnh content markings:

#### Unmark Element

Bỏ đánh dấu 1 element không cần dịch (ví dụ: code block, số liệu, header trang):

```python
result = api("UnmarkElement", {
    "bookId": book_id,
    "filePath": FILE_PATH,
    "contentId": CONTENT_ID
})
print(result["message"])
```

#### Change Element Tag

Đổi tag của element (ví dụ: đổi từ paragraph sang heading):

```python
result = api("ChangeElementTag", {
    "bookId": book_id,
    "filePath": FILE_PATH,
    "contentId": CONTENT_ID,
    "tag": "h2"
})
print(result["message"])
```

## Bước tiếp theo

| Bạn muốn... | Dùng skill |
|-------------|------------|
| Phân tích sách trước khi dịch (bước tiếp theo bắt buộc cho sách mới) | `aio-epub-analyze` |
| Bắt đầu dịch chương đầu tiên (sau khi analyze) | `aio-epub-translate` |
| Xem tiến độ và quản lý sách | `aio-epub-manage` |
| Chỉnh sửa guideline trước khi dịch | `aio-epub-manage` (phần Guidelines) |

**Workflow**: `aio-epub-setup` → **`aio-epub-upload`** → `aio-epub-analyze` → `aio-epub-translate` → `aio-epub-quality` → `aio-epub-review` → `aio-epub-export`
