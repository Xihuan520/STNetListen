# STNetListen 完整镜像最终验收报告

- 生成时间（UTC）：2026-12-31 19:49:54 UTC
- 上游：https://github.com/zhenlintie/STNetListen
- 镜像：https://github.com/Xihuan520/STNetListen
- 离线归档 Release：[mirror-nightly-20261231](https://github.com/Xihuan520/STNetListen/releases/tag/mirror-nightly-20261231)（预发布）

## 1. 结论

⚠️ 存在异常，详见 `FINAL-VERIFICATION.json` 与 `UPLOAD-CHECK.txt`。


## 2. Git 引用与历史

- 上游 master：`None`
- 目标 master（含镜像文档提交）：`None`
- 上游历史为目标祖先：**否**
- heads/tags 缺失或不一致：**0**
- 无 tag、无 PR 引用、无子模块；完整远端引用见 `attachment-fetch-report.json`。

## 3. 元数据与附件

| 项目 | 结果 |
|---|---:|
| 提交数 / 受版本控制文件 | 7 / 19 |
| Issue / PR | 0 / 0 |
| Release / 上游 Release 附件 | 0 / 0 |
| 仓库内二进制 | 1：`screenshot.PNG`（已复制并校验） |
| 外链取证 | 3 条，均 HTTP 200 |
| Wiki / Pages | 不存在 / 不存在 |

## 4. Release 资产（首批）回拉校验

| 资产 | 远端大小 | 下载大小 | SHA256 | 结果 |
|---|---:|---:|---|:--:|
| `SHA256SUMS-20261231-194625.txt` | 243 | 243 | `9b984625a15b5de6b59986e00996863bfdd695a121552276d45c7b611731d909` | ✅ |
| `SHA256SUMS.txt` | 243 | 243 | `9b984625a15b5de6b59986e00996863bfdd695a121552276d45c7b611731d909` | ✅ |
| `STNetListen-FINAL-VERIFICATION.json` | 6776 | 6776 | `5cc526fdf381a3c789fa0f304b351954454815913b2551c174ea79dcc5e1c22b` | ✅ |
| `STNetListen-FINAL-VERIFICATION.md` | 3832 | 3832 | `d0296822b4aff5d5313aca721ac1669413581a0f3b5001aa909670b39d3d3c37` | ✅ |
| `STNetListen-SHA256SUMS.txt` | 1320 | 1320 | `6773b2e174a670cdfc740f89c4fa546a3971b5827d70fcd8ac6eb7a38720a9a4` | ✅ |
| `STNetListen-all-refs-20261231-194625.bundle` | 58922 | 58922 | `c739a08ab4187617e2cdd1ac9a2c7bc3ec3b285ec0bf20bcaf9a7e56435a2ec5` | ✅ |
| `STNetListen-attachment-fetch-report.json` | 3418 | 3418 | `8a8f314247f56ea8dea4a14967e319038679ee17c5f6570f3e809cbf2fe14692` | ✅ |
| `STNetListen-attachment-report.md` | 2691 | 2691 | `f28367fa2214f5b4749f53f2dda663ad0a3c7babe5daec490423008c2bad4b5a` | ✅ |
| `STNetListen-commit-history.json` | 1350 | 1350 | `2253ce27795f7569cdcc2597c33d69dd49c43c3e4923d77f5e421f861c68c333` | ✅ |
| `STNetListen-external-url-fetch.json` | 1703 | 1703 | `5c9410bbd99b91d0e21df7c675e76f8009c50f545060b33d1ab6451a90e62f93` | ✅ |
| `STNetListen-mirror-metadata-20261231-194625.tar.gz` | 44154 | 44154 | `2b5139dc921c825878ca704a1f22ea04ed9c2d4d2c736164869762be0dc802c1` | ✅ |
| `STNetListen-screenshot.PNG` | 13306 | 13306 | `84dd01eee4ab7dbc744f7f3a465c5588c498e7eeb203b5728702188e16a80737` | ✅ |
| `STNetListen-source-c137185.tar.gz` | 19987 | 19987 | `f2376da80a27c891428deb0d8fc912b116aff2682629adff4c67ac1e7deb5a1b` | ✅ |
| `STNetListen-tracked-files-manifest.json` | 6380 | 6380 | `4c6ea3134d2dec7a397bdd9f2a796467e08072531a7857e870e68d9ac6131b5a` | ✅ |
| `archive-SHA256SUMS.txt` | 243 | 243 | `9b984625a15b5de6b59986e00996863bfdd695a121552276d45c7b611731d909` | ✅ |

## 5. 离线复跑

```bash
cd /home/user/stnetlisten-mirror-20270101
bash mirror/scripts/run.sh
git --git-dir=bare bundle verify <最新 STNetListen-all-refs-*.bundle>
cd release-assets && sha256sum -c STNetListen-SHA256SUMS.txt
```

说明：第二版 bundle/元数据包、综合校验和与最终全量下载验收日志 `UPLOAD-CHECK.txt` 为后续追加资产；历史版本资产全部保留，未做删除或强制覆盖源码引用。
