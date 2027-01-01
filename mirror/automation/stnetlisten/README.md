# STNetListen 自动化过程脚本

这些是 2027-01-01 完整镜像过程中使用的**专项脚本**；通用镜像框架在
`mirror/scripts/`（`mirror.py`、`git_sync.sh`、`run.sh`）。

- `env.sh`：上游/目标仓库、目录、分支等环境变量（无令牌）。
- `build_evidence.py`：生成文件哈希、外链抓取、附件清单与专项报告。
- `finalize.py` / `finish.py` / `correct_and_archive.py`：Release 资产归集、
  远端下载校验、Git 祖先校验、bundle/元数据归档与上传。
- `retry_upload_verify.py`：GitHub 5xx/超时后的逐文件退避上传与全量 SHA256 验收。

完整控制台日志见 `mirror/logs/`；最终 JSON/Markdown 报告、Release 正文和
上传验收日志见 `mirror/final/`。

> 注：脚本中的绝对路径是当时云主机路径；复跑前按实际位置修改 `env.sh`。
