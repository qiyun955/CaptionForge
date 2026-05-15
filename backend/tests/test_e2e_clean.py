"""
CaptionForge 完整端到端测试（干净环境）
"""
import requests
import sys

BASE = "http://localhost:8000/api"
results = []


def _raise(msg):
    raise AssertionError(msg)


def test(name, func):
    try:
        func()
        results.append(("PASS", name))
        print(f"  PASS  {name}")
    except AssertionError as e:
        results.append(("FAIL", name, str(e)))
        print(f"  FAIL  {name}: {e}")
    except Exception as e:
        results.append(("ERROR", name, str(e)))
        print(f"  ERROR {name}: {type(e).__name__}: {e}")


print("=" * 60)
print("CaptionForge E2E Test (Clean Environment)")
print("=" * 60)

# ---- 基础 API ----
test("1. 健康检查", lambda: (
    requests.get(f"{BASE}/health", timeout=5).json()["code"] == "SUCCESS"
    or _raise("health check failed")
))

test("2. 系统信息", lambda: (
    "gpu" in requests.get(f"{BASE}/system/info", timeout=5).json()["data"]
    or _raise("system info missing gpu")
))

# ---- 视频上传 ----
test("3. 上传初始化(MP4)", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "demo.mp4", "file_size": 5242880, "mime_type": "video/mp4"
    }, timeout=5).json()["code"] == "SUCCESS"
    or _raise("upload init failed")
))

test("4. 拒绝.exe格式", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "test.exe", "file_size": 1024, "mime_type": "application/exe"
    }, timeout=5).status_code == 400
))

test("5. 拒绝>2GB文件", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "huge.mp4", "file_size": 3221225472, "mime_type": "video/mp4"
    }, timeout=5).status_code == 400
))

test("6. 拒绝0字节文件", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "empty.mp4", "file_size": 0, "mime_type": "video/mp4"
    }, timeout=5).status_code == 400
))

test("7. 不存在视频返回404", lambda: (
    requests.get(f"{BASE}/videos/nonexistent-id", timeout=5).status_code == 404
))

# ---- 完整上传流程 ----
init_resp = requests.post(f"{BASE}/videos/upload", data={
    "filename": "full_test.mp4", "file_size": 10485760, "mime_type": "video/mp4"
}, timeout=5).json()
upload_id = init_resp["data"]["upload_id"]

# 上传2个分片
import io
chunk_data = b"x" * (5 * 1024 * 1024)  # 5MB fake chunk
test("8. 分片上传", lambda: (
    requests.post(f"{BASE}/videos/upload/chunk", data={
        "upload_id": upload_id, "chunk_index": "0"
    }, files={"chunk": ("chunk", io.BytesIO(chunk_data), "application/octet-stream")}, timeout=30)
    .json()["code"] == "SUCCESS"
))

complete_resp = requests.post(
    f"{BASE}/videos/upload/complete",
    params={"upload_id": upload_id}, timeout=10
).json()
test("9. 完成上传合并", lambda: complete_resp["code"] == "SUCCESS")

video_id = complete_resp["data"]["id"]

# ---- 字幕 CRUD ----
add_resp = requests.post(f"{BASE}/videos/{video_id}/subtitles", params={
    "start_time": 0.0, "end_time": 3.5, "text": "Hello World"
}, timeout=5).json()
seg1_id = add_resp["data"]["id"]
test("10. 添加字幕", lambda: add_resp["code"] == "SUCCESS")

add_resp2 = requests.post(f"{BASE}/videos/{video_id}/subtitles", params={
    "start_time": 3.5, "end_time": 7.0, "text": "Second Line"
}, timeout=5).json()
seg2_id = add_resp2["data"]["id"]
test("11. 添加第二条字幕", lambda: add_resp2["code"] == "SUCCESS")

segs = requests.get(f"{BASE}/videos/{video_id}/subtitles", timeout=5).json()["data"]
test("12. 字幕列表(2条)", lambda: len(segs) == 2)

upd = requests.put(f"{BASE}/subtitles/{seg1_id}", params={"text": "Updated Text"}, timeout=5).json()
test("13. 修改字幕文本", lambda: upd["data"]["is_edited"] is True and upd["data"]["text"] == "Updated Text")

upd_time = requests.put(f"{BASE}/subtitles/{seg1_id}", params={"start_time": 1.5, "end_time": 5.0}, timeout=5).json()
test("14. 修改字幕时间", lambda: upd_time["data"]["start_time"] == 1.5 and upd_time["data"]["end_time"] == 5.0)

test("15. 批量时间偏移", lambda: (
    requests.put(f"{BASE}/videos/{video_id}/subtitles/batch", params={"time_offset": 0.5}, timeout=5)
    .json()["code"] == "SUCCESS"
))

# ---- 导出 ----
srt = requests.get(f"{BASE}/videos/{video_id}/export", params={"format": "srt"}, timeout=5).text
test("16. SRT导出格式", lambda: "-->" in srt and "Updated Text" in srt)

vtt = requests.get(f"{BASE}/videos/{video_id}/export", params={"format": "vtt"}, timeout=5).text
test("17. VTT导出格式", lambda: vtt.startswith("WEBVTT") and "." in vtt.split("\n")[2])

test("18. 拒绝不支持导出格式", lambda: (
    requests.get(f"{BASE}/videos/{video_id}/export", params={"format": "pdf"}, timeout=5).status_code == 400
))

# ---- 删除 ----
test("19. 删除字幕", lambda: requests.delete(f"{BASE}/subtitles/{seg2_id}", timeout=5).json()["code"] == "SUCCESS")

test("20. 不存在字幕404", lambda: (
    requests.put(f"{BASE}/subtitles/nonexistent", params={"text": "x"}, timeout=5).status_code == 404
))

test("21. 删除视频", lambda: (
    requests.delete(f"{BASE}/videos/{video_id}", timeout=5).json()["code"] == "SUCCESS"
))

test("22. 已删除视频404", lambda: (
    requests.get(f"{BASE}/videos/{video_id}", timeout=5).status_code == 404
))

# ---- Summary ----
passed = sum(1 for r in results if r[0] == "PASS")
failed = sum(1 for r in results if r[0] == "FAIL")
errors = sum(1 for r in results if r[0] == "ERROR")

print()
print("=" * 60)
print(f"Result: PASS={passed} | FAIL={failed} | ERROR={errors} | TOTAL={len(results)}")
print("=" * 60)

if failed > 0 or errors > 0:
    print("\nFailures:")
    for r in results:
        if r[0] in ("FAIL", "ERROR"):
            print(f"  {r[0]}: {r[1]} - {r[2] if len(r) > 2 else ''}")
    sys.exit(1)
else:
    print("All tests passed!")
