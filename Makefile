# 外部依赖一键安装。
#
# 本仓 skill 已全部第一方化；仍依赖的仓外 skill（梳理见 README「外部依赖」）：
#   - openspec-explore / openspec-propose / openspec-apply-change / openspec-archive-change
#       由 @fission-ai/openspec CLI 生成，不发布为独立 skill 包
#   - grilling / grill-with-docs / domain-modeling / codebase-design / diagnosing-bugs   来自 mattpocock/skills
#   - playwright + axe-core（taskrail/scripts/ui_evidence_check.py 的运行时，非 skill）：
#       pip install playwright && playwright install chromium；在交付仓 npm i -D axe-core
#   - acpx（二进制，非 skill）                        agent-roster 的委派执行，https://acpx.sh
#
# 本 Makefile 提供外部依赖的独立安装与检查路径，默认目标目录为 ~/.agents/skills。
# 若你的环境已通过其他工具（如 senv skill / openspec init）管理这些依赖，可按需只跑 make check-deps。

DEFAULT_SKILLS_DIR := $(HOME)/.agents/skills
SKILLS_DIR ?= $(DEFAULT_SKILLS_DIR)

MATT_SKILLS   := grilling grill-with-docs domain-modeling codebase-design diagnosing-bugs
OPENSPEC_SKILLS := openspec-explore openspec-propose openspec-apply-change openspec-archive-change

EXTERNAL := $(OPENSPEC_SKILLS)

.PHONY: help install-deps install-matt install-openspec install-acpx check-deps check-installed check-names check-style

help:
	@echo "make install-deps          安装必选外部依赖（openspec-*）并跑 check"
	@echo "make install-matt          可选：安装 grilling / grill-with-docs / domain-modeling / codebase-design / diagnosing-bugs"
	@echo "make install-openspec      只生成并安装 openspec-* 四件套（经 npx @fission-ai/openspec）"
	@echo "make install-acpx          agent-roster 的执行依赖 acpx：检测缺失并给出安装入口"
	@echo "make check-deps            检查必选外部依赖（openspec-*）是否就绪（缺项非零退出）"
	@echo "make check-installed       检查 SKILLS_DIR 下已安装 skill 的相对链接（断链非零退出）"
	@echo "make check-style           输出风格检查：意图复述字段齐全（错误）；SKILL.md >8KB、description >300 字符或含反向表述、引用链超一层、禁令词偏多、复述过长（告警）"
	@echo "make check-names           扫描 skills/audit/docs/根文档里的具体项目名（.project-denylist；命中非零退出）"

install-deps: install-openspec
	@$(MAKE) --no-print-directory check-deps

install-matt:
	@[ "$(SKILLS_DIR)" = "$(DEFAULT_SKILLS_DIR)" ] || echo "注意：install-matt 经 npx skills add -g 装到其全局目录，不受 SKILLS_DIR=$(SKILLS_DIR) 影响" >&2
	npx -y skills add mattpocock/skills -g -y $(addprefix -s ,$(MATT_SKILLS))

install-openspec:
	@mkdir -p $(SKILLS_DIR)
	@tmp=$$(mktemp -d); \
	npx -y @fission-ai/openspec@latest init --tools agents --no-animation "$$tmp/project" >/dev/null || { rm -rf "$$tmp"; exit 1; }; \
	found=0; \
	for d in "$$tmp"/project/.agents/skills/openspec-*; do \
		[ -d "$$d" ] || continue; \
		rm -rf "$(SKILLS_DIR)/$$(basename "$$d")"; \
		cp -R "$$d" "$(SKILLS_DIR)/"; \
		found=$$((found+1)); \
	done; \
	rm -rf "$$tmp"; \
	if [ $$found -eq 0 ]; then echo "openspec init 未生成 openspec-* skill，检查 npx/网络" >&2; exit 1; fi; \
	echo "openspec-*（$$found 个）→ $(SKILLS_DIR)"

install-acpx:
	@command -v acpx >/dev/null && echo "acpx 已安装：$$(command -v acpx)" || \
	echo "未自动安装 acpx。它是 agent-roster 的运行时二进制（不在 skills 包里），请按 https://acpx.sh 的安装方式手动安装。"

check-deps:
	@miss=0; \
	for s in $(EXTERNAL); do \
		if [ -f "$(SKILLS_DIR)/$$s/SKILL.md" ]; then echo "ok    $$s"; \
		else echo "MISS  $$s"; miss=1; fi; \
	done; \
	if command -v acpx >/dev/null; then echo "ok    acpx"; \
	else echo "WARN  acpx 未安装（仅 agent-roster 委派执行需要，见 make install-acpx）"; fi; \
	exit $$miss

check-installed:
	python3 scripts/check_installed_links.py "$(SKILLS_DIR)"

check-names:
	python3 scripts/check_no_project_names.py

check-style:
	python3 scripts/check_output_style.py
