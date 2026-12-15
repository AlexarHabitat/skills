# 运维手册：迁移、索引、备份恢复与版本管理

## 1. 工作区布局与 schema 版本

```text
<home>/
  registry/skills.sqlite
  store/<source_id>/<revision>/<skill_path>/...
  profiles/ manifests/ overrides/ quarantine/ benchmarks/ runtime/ adapters/ logs/
```

- Schema 版本存于 SQLite `PRAGMA user_version`（当前 `1`，见 `src/skill_manager/db.py` `SCHEMA_VERSION`）。
- `doctor` 校验 `schema_version`、目录、FTS 计数、store 文件存在性、所有 active 版本的内容哈希。
- **迁移约定**：新版本 schema 变更时，在 `db.py` 中递增 `SCHEMA_VERSION` 并追加一次性迁移函数（`ALTER TABLE` / 重建 FTS）；本仓库 v1 尚无需迁移脚本。迁移前先做 `.sqlite` 文件备份（见下节）。

## 2. 重建索引

FTS 索引可从不可变 store 完整重建（等价于重建后结果一致，测试 `test_fts_rebuild_consistency` 覆盖）：

```bash
python -m skill_manager.cli --home <home> doctor      # 先确认 store 完整
python - <<'PY'
from pathlib import Path
import sys; sys.path.insert(0, "src")
from skill_manager.db import connect
from skill_manager.registry import rebuild_all_fts
home = Path("<home>")
conn = connect(home)
print("rebuilt", rebuild_all_fts(conn, home))
conn.commit()
PY
```

单技能重建：`registry.rebuild_fts_for_skill(conn, home, skill_id)`（导入/回滚时自动调用）。

## 3. 备份与恢复

数据全部在 `<home>` 目录内，无外部服务：

```bash
# 备份（停掉 MCP 客户端后执行；SQLite 使用在线备份 API 更安全）
python - <<'PY'
import sqlite3, shutil
from pathlib import Path
home = Path("<home>")
src = sqlite3.connect(str(home / "registry" / "skills.sqlite"))
dst = sqlite3.connect("<backup>/skills.sqlite")
src.backup(dst); dst.close(); src.close()
shutil.copytree(home / "store", "<backup>/store", dirs_exist_ok=True)
shutil.copytree(home / "manifests", "<backup>/manifests", dirs_exist_ok=True)
PY

# 恢复：把备份复制回新的 --home 路径后运行 doctor
python skillman.py --home <new-home> doctor
```

## 4. 更新、锁定与回滚

- **更新检查**：`check-updates [--source <namespace>]`。git 源用 `git ls-remote <url> HEAD` 对比记录的 commit；本地源重新扫描当前目录并对比内容哈希；离线不可判定时明确标 `update_available: null`。
- **更新**：`update <namespace> [--ref <branch>]` 重新导入，源内同名同路径技能生成新版本并切换 active；旧版本与旧 store 目录保留。
- **版本锁定**：`plan create` 生成的 `manifests/<name>.json` 固定每个 need 的 `id / version_id / revision / content_hash / status / score`；`load_skill` 支持传 `revision`（revision、content_hash 或其前缀、version_id）锁定读取。
- **回滚**：`rollback <skill-id> [--to-version <n>]` 原子切换 `skills.active_version_id`，同步 compat 并重建 FTS；回滚后 `doctor` 验证 active 哈希与 store 一致。
- **生命周期**：`review <id> --status reviewed|tested|stable|deprecated|quarantined`（作用于当前 active 版本）。`deprecated`/`quarantined` 不参与检索与解析。

## 5. 来源与许可

- `sources` 表记录 `type/url/revision/license/trust/synced_at`；导入 git 仓库时自动检测 LICENSE（MIT / Apache-2.0 / BSD / GPL / MPL / ISC / UNKNOWN）。
- 许可证不明（`UNKNOWN`/空）不阻止本地导入但记录在案；对外分发前需人工确认。
- 不执行任何导入技能中的脚本；P5 才可能引入受限运行器。

## 6. 卸载

```bash
# 免安装运行：直接删除本仓库即可；数据在 <home>（默认 ~/.skillman），按需删除
rm -rf <home>
# 若曾 pip install -e .：pip uninstall skill-manager
```

外部 Harness 的配置（Codex/OpenCode/Claude Code）需手动移除对应 `skill_manager` MCP 条目；`skillman` 不会自动修改外部配置。
