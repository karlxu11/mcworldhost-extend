"""MCWorldHost 自动拉起：登录 → 服务器页 → OFFLINE 就点 Start → 轮询 RUNNING。

2026-12-21 面板侦察实证：自研 Next.js 面板，无 API/Schedules；
服务器页 /manage/{id}，顶部按钮组 Start/Restart/Stop/Kill，
RUNNING 时 Start 为 disabled，状态徽章文案 RUNNING/OFFLINE。
与续期共用 mcworldhost_cf 的登录与 WARP 出口。
"""
import os
import re
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(1, os.path.join(os.path.dirname(_HERE), "scripts"))
from mcworldhost_cf import open_session, sign_in, _debug_snapshot  # noqa: E402

BASE = "https://mcworldhost.de"


def log(msg):
    print(msg, flush=True)


def find_manage_url(page):
    """从 dashboard 的 Manage 链接拿 /manage/{id}，不写死服务器 ID。"""
    page.goto(f"{BASE}/dashboard", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(5000)
    href = page.evaluate(
        "() => { const a = [...document.querySelectorAll('a')]"
        ".find(x => /\\/manage\\/[a-z0-9]+/.test(x.getAttribute('href') || ''));"
        " return a ? a.getAttribute('href') : null; }"
    )
    if not href:
        return None
    return href if href.startswith("http") else BASE + href


def read_status(page):
    try:
        text = page.locator("body").inner_text(timeout=10000)
    except Exception:
        return None
    m = re.search(r"\b(RUNNING|OFFLINE|STARTING|STOPPING|SLEEPING)\b", text)
    return m.group(1) if m else None


def click_start(page):
    # 用户 2026-12-21 定：不用先判 offline，直接点 Restart；
    # Restart 不可用（offline 时大概率禁用）再退 Start。
    btn = page.get_by_role("button", name=re.compile(r"^restart$", re.I)).first
    if not btn.count() or not btn.is_enabled():
        btn = page.get_by_role("button", name=re.compile(r"^start$", re.I)).first
    if not btn.count():
        btn = page.locator("button", has_text=re.compile(r"^\s*(restart|start)\s*$", re.I)).first
    if not btn.count() or not btn.is_enabled():
        return False
    btn.scroll_into_view_if_needed(timeout=5000)
    try:
        btn.click(timeout=8000)
    except Exception:
        log("Start 普通点击超时，改 force/JS 点击")
        try:
            btn.click(timeout=5000, force=True)
        except Exception:
            btn.evaluate("el => el.click()")
    return True


def main():
    email = os.environ.get("MCWH_EMAIL", "").strip()
    password = os.environ.get("MCWH_PASSWORD", "")
    if not email or not password:
        log("缺少 MCWH_EMAIL / MCWH_PASSWORD")
        return 2
    pw, browser, page = open_session(BASE)
    try:
        sign_in(page, BASE, email, password)
        log("✅ 登录完成，url=" + page.url)
        manage = find_manage_url(page)
        if not manage:
            log("::error::dashboard 找不到 Manage 链接")
            _debug_snapshot(page, "start_no_manage")
            return 2
        page.goto(manage, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(6000)
        status = read_status(page)
        log(f"当前状态: {status}")
        if status in ("STARTING",):
            log("正在启动中，等待 RUNNING")
        elif not click_start(page):
            log("::error::Start 按钮不可用（状态=" + str(status) + "）")
            _debug_snapshot(page, "start_no_button")
            return 2
        else:
            log("已点击 Restart/Start，等待 RUNNING")
        deadline = time.time() + 300
        while time.time() < deadline:
            page.wait_for_timeout(15000)
            try:
                page.reload(wait_until="domcontentloaded")
            except Exception:
                pass
            page.wait_for_timeout(4000)
            status = read_status(page)
            log(f"轮询状态: {status}")
            if status == "RUNNING":
                log("✅ 自动拉起成功，服务器 RUNNING")
                return 0
        log("::error::5 分钟内未变 RUNNING")
        _debug_snapshot(page, "start_timeout")
        return 2
    finally:
        try:
            browser.close()
            pw.stop()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
