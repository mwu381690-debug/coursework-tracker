# Coursework Tracker · 作业进度管理

面向同时学习多门课程的学生，将“记录任务 → 按截止日期查看 → 标记完成 →
查看进度 → 导出清单”连接成完整流程。数据保存在本机 SQLite 数据库中，
不上传到云端，不需要账号或网络。本项目独立于网页提取作业。

## 功能

- 按课程新增作业和 ISO 日期形式的截止日期。
- 按课程、完成状态、是否逾期筛选，按截止日期排序。
- 标记完成或重新打开任务。
- 汇总总数、完成数、待办数、逾期数。
- 导出 UTF-8 BOM CSV，供 Excel 查看；已有文件不覆盖。
- 校验空内容、不合法日期和不存在的任务编号；SQL 参数化执行。

截止日期按本地日历日期计算；截止当天不算逾期。CSV 对可能被表格软件
当成公式的课程名和标题添加前导单引号。不提供提醒推送或多用户同步。

## 安装与使用

需要 Python 3.12+ 和 uv，运行时只依赖 Python 标准库。

```bash
uv sync --locked --no-editable
uv run --no-sync coursework-tracker --help
uv run --no-sync coursework-tracker --db demo.db add OSSDT "Complete report" --due 2027-01-10
uv run --no-sync coursework-tracker --db demo.db list --status pending
uv run --no-sync coursework-tracker --db demo.db done 1
uv run --no-sync coursework-tracker --db demo.db summary
uv run --no-sync coursework-tracker --db demo.db reopen 1
uv run --no-sync coursework-tracker --db demo.db export tasks.csv
```

在全新的 demo.db 上，上述 add 输出 `Added task #1`，完成后 summary 输出：

```text
total: 1
done: 1
pending: 0
overdue: 0
```

不指定 `--db` 时使用用户主目录下 `.coursework-tracker.db`；示例数据库应为
新文件，重复执行会继续新增任务。导出文件已存在时命令报错，原文件保留。
数据库和 CSV 是用户数据，请自行备份，不应提交到公开仓库。

## 结构与设计

```text
src/coursework_tracker/
  store.py       # 数据模型、校验、SQLite、筛选、统计和导出
  cli.py         # argparse 子命令和用户错误输出
  __init__.py    # 公共入口
  __main__.py    # python -m coursework_tracker
tests/           # 使用临时数据库的自动化测试
```

每次数据库操作关闭连接，写入使用事务。日期以规范 ISO 字符串存储，
因此字典序与日期顺序一致；测试对日期边界使用固定日期。

## 开发与验证

```bash
uv run --no-sync pytest --cov=coursework_tracker --cov-branch --cov-report=term-missing
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync pre-commit install
uv run --no-sync pre-commit run --all-files
uv build
```

Git 提交前激活 `.venv` 并确保 uv 在 PATH。Windows Python 3.12 的中文路径
采用非 editable 安装以避免 .pth 解码问题；修改源码后重新安装项目。
CI 在 push/PR 时测试、检查并构建 Wheel/sdist，验证独立环境安装，并保存制品。

安装构建后的 Wheel：

```bash
uv venv .install-check
uv pip install --python .install-check/bin/python dist/coursework_tracker-0.1.0-py3-none-any.whl
```

Windows 将 Python 路径替换为 `.install-check/Scripts/python.exe`，安装后的
命令位于相邻 Scripts 目录。无须 Docker、PyPI 或在线数据库。

## 局限与工具说明

目前没有删除、批量导入和修改截止日期功能，也没有跨设备同步。CSV 导出
不等同于数据库备份。命令行与数据库层由 Codex 辅助设计、实现与测试；
学生需阅读并理解代码后使用，工具验证不等同于学生已完成人工审阅。

MIT License，见 LICENSE。没有复制第三次作业的业务代码。
