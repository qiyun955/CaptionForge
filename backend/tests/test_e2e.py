"""
CaptionForge 端到端集成测试脚本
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
print("CaptionForge 端到端集成测试")
print("=" * 60)

# 1. Health check
test("健康检查", lambda: (
    requests.get(f"{BASE}/health").json()["code"] == "SUCCESS" or _raise("bad code")
))

# 2. System info
def _test_sys():
    r = requests.get(f"{BASE}/system/info").json()
    assert "gpu" in r["data"]
    assert "recommended_model" in r["data"]

test("系统信息", _test_sys)

# 3. Upload init normal
def _test_upload():
    r = requests.post(f"{BASE}/videos/upload", data={
        "filename": "e2e.mp4", "file_size": 10485760, "mime_type": "video/mp4"
    }).json()
    assert r["code"] == "SUCCESS"

test("上传初始化(正常)", _test_upload)

# 4. Reject invalid format
test("拒绝不支持格式", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "test.exe", "file_size": 1024, "mime_type": "application/exe"
    }).status_code == 400 or _raise("should be 400")
))

# 5. Reject oversized
test("拒绝超大文件", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "huge.mp4", "file_size": 3221225472, "mime_type": "video/mp4"
    }).status_code == 400 or _raise("should be 400")
))

# 6. Reject zero size
test("拒绝零字节文件", lambda: (
    requests.post(f"{BASE}/videos/upload", data={
        "filename": "empty.mp4", "file_size": 0, "mime_type": "video/mp4"
    }).status_code == 400 or _raise("should be 400")
))

# 7. Video list
videos_data = requests.get(f"{BASE}/videos").json()["data"]
test("视频列表", lambda: isinstance(videos_data, list))

# 8. 404 for nonexistent video
test("不存在视频返回404", lambda: (
    requests.get(f"{BASE}/videos/nonexistent-id").status_code == 404 or _raise("should be 404")
))

# Subtitle tests
if videos_data:
    vid = videos_data[0]["id"]

    r = requests.post(f"{BASE}/videos/{vid}/subtitles", params={
        "start_time": 0.0, "end_time": 3.5, "text": "E2E_Line1"
    }).json()
    seg1_id = r["data"]["id"]
    test("添加字幕", lambda: r["code"] == "SUCCESS")

    r2 = requests.post(f"{BASE}/videos/{vid}/subtitles", params={
        "start_time": 3.5, "end_time": 7.0, "text": "E2E_Line2"
    }).json()
    seg2_id = r2["data"]["id"]
    test("添加第二条字幕", lambda: r2["code"] == "SUCCESS")

    segs = requests.get(f"{BASE}/videos/{vid}/subtitles").json()["data"]
    test("字幕列表(>=2)", lambda: len(segs) >= 2)

    r_upd = requests.put(f"{BASE}/subtitles/{seg1_id}", params={"text": "UpdatedE2E"})
    test("修改字幕文本", lambda: r_upd.json()["data"]["is_edited"] is True)

    r_time = requests.put(f"{BASE}/subtitles/{seg1_id}", params={"start_time": 1.0, "end_time": 4.5})
    test("修改字幕时间", lambda: r_time.json()["data"]["start_time"] == 1.0)

    test("批量时间偏移", lambda: (
        requests.put(f"{BASE}/videos/{vid}/subtitles/batch", params={"time_offset": 1.0}).json()["code"] == "SUCCESS"
    ))

    test("SRT导出", lambda: "-->" in requests.get(f"{BASE}/videos/{vid}/export", params={"format": "srt"}).text)
    test("VTT导出", lambda: requests.get(f"{BASE}/videos/{vid}/export", params={"format": "vtt"}).text.startswith("WEBVTT"))
    test("拒绝不支持导出格式", lambda: (
        requests.get(f"{BASE}/videos/{vid}/export", params={"format": "txt"}).status_code == 400
    ))
    test("删除字幕", lambda: requests.delete(f"{BASE}/subtitles/{seg2_id}").json()["code"] == "SUCCESS")
    test("不存在字幕返回404", lambda: (
        requests.put(f"{BASE}/subtitles/nonexistent", params={"text": "x"}).status_code == 404
    ))
else:
    print("  SKIP  字幕相关测试（无视频数据）")

# Summary
passed = sum(1 for r in results if r[0] == "PASS")
failed = sum(1 for r in results if r[0] == "FAIL")
errors = sum(1 for r in results if r[0] == "ERROR")

print()
print("=" * 60)
print(f"测试结果: PASS={passed} | FAIL={failed} | ERROR={errors} | TOTAL={len(results)}")
print("=" * 60)

if failed > 0 or errors > 0:
    print("\n失败/错误详情:")
    for r in results:
        if r[0] in ("FAIL", "ERROR"):
            print(f"  {r[0]}: {r[1]} - {r[2] if len(r) > 2 else ''}")
    sys.exit(1)
else:
    print("全部测试通过!")
