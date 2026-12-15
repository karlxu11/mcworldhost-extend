MCWorldHost 广告续期脚本（2026-12-15 修复版）

文件：
- mcwh_extend.py：广告续期主脚本（已修复）
- mcworldhost_cf.py：登录/浏览器辅助模块，与主脚本同目录（未改）
- mcworldhost_extend.yml：GitHub Actions 工作流备份，checkout 路径需按你的仓库改

2026-12-15 实测根因与修复：
1. 冷却中 Start ad 按钮 disabled，且页面内倒计时不会自行走完，必须刷新页面才更新状态。旧版在同一页面死等、直接点禁用按钮抛超时，表现为「找不到 Start ad」。修复：轮询等按钮可用，禁用就刷新重试；冷却等待和每次续期后都刷新。
2. 30 秒倒计时结束后奖励不自动到账，按钮变为 Claim +24h，必须点它才续期。旧版要等核验失败 45 秒才补点。修复：倒计时后直接轮询等 Claim 出现并点击，再核验到期推进。
3. 按钮定位放宽：英文原文 Start ad，不锚定首尾，滚动到可见再点。
实测验证（用户浏览器手动走通一次）：Today 6/8→7/8，到期确切 +24h；广告 iframe 全部连接被拒绝、无视频画面时流程仍可到账。

依赖：Python、playwright==1.58.0、Playwright Chromium；Linux 需 Xvfb。环境变量 MCWH_EMAIL、MCWH_PASSWORD 必填；可选 MCWH_PROXY、MCWH_EXTEND_BUDGET_MIN、MCWH_EXTEND_MAX。
注意：脚本本身未经完整自动跑通验证（无账号凭据在手），流程每一步已按实测页面行为对齐；首次运行请看日志的核验结果。
