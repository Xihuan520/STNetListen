本 Release 由自动化镜像脚本生成，包含：

- `STNetListen-all-refs.bundle`：全部分支/标签/PR 引用的 Git bundle
- `STNetListen-mirror-metadata-20261231.tar.gz`：Issue/PR/评论/元数据/索引
- `SHA256SUMS.txt`：全部离线文件的 SHA256
- PyPI 历史发行包补档（上游缺少对应 Release 时集中存放于此）
- 各版本源码包与原始 Release 附件见对应版本 Release。

重新生成可执行 `mirror/scripts/run.sh`，同名且校验一致的资产会跳过，不删除历史文件。

---
<!-- mirror-footer: v1 -->
本 Release 由 Xihuan520 自动镜像归档；上游原始说明如下，附件经 SHA256 校验。PyPI 补档与逐版本源码包见附件及 `mirror/metadata/release-assets-manifest.json`。

---

## STNetListen 专项交付清单（2026-12-31 19:48:11 UTC）

- 上游提交/分支/文件/附件/外链/Wiki/Pages 核对结果：**存在异常，见验收 JSON**
- 源码快照：`STNetListen-source-c137185.tar.gz`
- 仓库内图片：`STNetListen-screenshot.PNG`（SHA256 `84dd01eee4ab7dbc744f7f3a465c5588c498e7eeb203b5728702188e16a80737`）
- 完整 Git bundle、元数据 tar、文件清单、外链记录、最终验收报告与综合 SHA256：见本 Release 附件。
- 自动化脚本与报告同时保存在仓库 `mirror/scripts/`、`mirror/reports/`。
