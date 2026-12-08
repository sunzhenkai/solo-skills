# Proposal: 新增通用浏览器验收脚本 verify_html.py

- 目标：把 SKILL.md 中手写的 Chrome 命令（去掉 --no-sandbox 后在容器/root 环境不可用）替换为可复用脚本。
- 范围：scripts/verify_html.py（自动选 Playwright 或 Chrome/Chromium；检查页面报错、#cnt-all 非零、顶栏三块不重叠并截图；无浏览器时返回 unverified 而非通过），SKILL.md 第 4 步、README、tests。
