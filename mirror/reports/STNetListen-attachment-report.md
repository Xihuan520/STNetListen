# STNetListen 附件与完整性专项核对报告

- 生成时间（UTC）：2026-12-31T19:45:41.583828+00:00
- 上游：https://github.com/zhenlintie/STNetListen
- 镜像：https://github.com/Xihuan520/STNetListen
- 上游默认分支：`master`，HEAD：`c137185218e7fad4928593a5f5f0bfadf2ff36b5`

## 1. 附件来源逐项核对

| 来源 | 数量 | 处理结果 |
|---|---:|---|
| GitHub Releases | 0 | 上游未发布任何 Release，因此无 Release 附件；已保存 `releases-full.json` 原始响应。 |
| Release 附件 | 0 | 无。 |
| Issue 附件（含图片） | 0 | Issue 总数为 0，无评论/附件。 |
| PR 附件（含图片） | 0 | PR 总数为 0，无评论/附件。 |
| 仓库内二进制/图片文件 | 1 | 已随 Git 完整归档，并在 `mirror/attachments/` 保留副本与 SHA256。 |
| README/源码外链 | 3 | 已逐一发起 HTTP 下载取证，结果见下表与 `external-url-fetch.json`。 |
| GitHub Pages | 否/无 | gh: Not Found (HTTP 404) |
| Wiki | 否/无 | remote: Repository not found.
fatal: repository 'https://github.com/zhenlintie/STNetListen.wiki.git/' not found |

### 仓库内二进制文件

| 文件 | 大小(B) | SHA256 | 附件副本 |
|---|---:|---|---|
| `screenshot.PNG` | 13306 | `84dd01eee4ab7dbc744f7f3a465c5588c498e7eeb203b5728702188e16a80737` | `mirror/attachments/screenshot.PNG` |

### 外链抓取记录

| URL | HTTP | 大小(B) | SHA256 |
|---|---:|---:|---|
| http://guides.cocoapods.org/using/using-cocoapods.html#should-i-ignore-the-pods-directory-in-source-control | 200 | 23513 | `2fef0fdb3440b6b4f21e00f7c72f6182d9f1d8184e7c2115e1a606b9dc51e6f8` |
| http://www.apple.com/DTDs/PropertyList-1.0.dtd | 200 | 1032 | `ddb17d259447b422d85da3a545288adb696d499fd0080223cf8b3642e4630b2f` |
| https://github.com/zhenlintie/STNetListen/raw/master/screenshot.PNG | 200 | 13306 | `84dd01eee4ab7dbc744f7f3a465c5588c498e7eeb203b5728702188e16a80737` |

## 2. Git 历史与引用

- 提交数：**7**（完整历史见 `commit-history.json`）。
- 分支：refs/heads/master。
- 标签：无。
- PR 引用：0 条。
- 子模块：none (.gitmodules absent)。
- 全部远端引用原始清单见 `attachment-fetch-report.json` 的 `all_remote_refs`。

## 3. 结论

上游是 2015 年的小型 iOS/Objective-C 工程（约 124KB），没有 Release、Issue、PR、标签、子模块或 Wiki；仓库内唯一媒体二进制为 `screenshot.PNG`，它已包含在完整 Git 历史、源码快照和离线 bundle 中，并额外复制到 `mirror/attachments/`。因此不存在“取不到的 Release/评论附件”；若后续上游新增附件，可重跑 `mirror/scripts/run.sh` 幂等补齐，历史资产只增不删。