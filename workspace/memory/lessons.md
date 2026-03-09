# lessons.md — 经验教训

## 2026-03-09: 图片下载陷阱

**问题**：直接 curl/wget 搜索引擎返回的图片 URL，经常下载到 HTML/XML 错误页面（如 `hellfire_wangzhe.jpg` 实际是 XML 文档）。
**原因**：搜索引擎的图片缩略图 URL 有时效性，过期后返回错误页面。
**预防**：
1. 必须使用 `image-search-sender` 技能，禁止手动 curl 图片
2. 发送图片前必须用 `file` 命令验证文件类型
3. 只有 `JPEG image data` 或 `PNG image data` 才是有效图片

## 2026-03-09: delivery-queue 死信循环

**问题**：delivery-queue 中失败的消息无限重试，导致钉钉反复收到"图片加载失败"的占位图。
**原因**：`to` 字段设置为 `"heartbeat"`（不是有效的钉钉 staffId），消息永远无法投递成功。
**预防**：
1. delivery 的 `to` 字段必须是有效的钉钉 staffId（如 `<YOUR_DINGTALK_STAFF_ID>`）
2. 定期检查 delivery-queue/failed 目录，超过 7 天的失败消息自动清理
3. weekly-cleanup 脚本已增加死信队列清理功能

## 2026-03-09: aliyun_code_interpreter 远程沙箱文件不在本地（严重！）
**问题**：使用 `aliyun_code_interpreter` 下载图片到 `/root/.openclaw/workspace/images/caiwenji.jpg`，code_interpreter 返回"成功下载"，但文件实际保存在**阿里云远程沙箱**中，本地服务器上该文件不存在。随后输出 `[DING:IMAGE path="..."]` 标签时，本地找不到文件，导致"图片上传失败"。
**原因**：`aliyun_code_interpreter` 是阿里云百炼提供的远程代码执行环境（MCP），它的文件系统与本地服务器完全隔离。在远程沙箱中执行的文件操作（下载、保存）不会同步到本地。
**预防**：
1. **绝对禁止**使用 `aliyun_code_interpreter` 下载图片或文件到本地路径——它下载的文件只在远程沙箱中
2. 下载图片必须使用本地 `exec` 工具执行 `image_search.py` 脚本（`image-search-sender` 技能）
3. 下载文件必须使用本地 `exec` 工具执行 `curl`/`wget` 命令
4. `aliyun_code_interpreter` 只适合用于数据分析、计算等不需要本地文件落盘的场景

### 教训：发送多张图片时只发了1张（2026-03-09）
- **问题**：用户要求发送5张蔡文姬图片，AI用 image_search.py 下载了5张，但回复中只写了1个 `[DING:IMAGE]` 标签
- **原因**：AI没有意识到需要为每张图片单独写一个 `[DING:IMAGE]` 标签
- **解决**：用户要求几张就必须写几个 `[DING:IMAGE]` 标签，每张图片一个，不能偷懒只发一张

### 教训：用户要求 1 张却发了 5 张（2026-03-09）
- **问题**：用户说"发一张王者荣耀多利亚照片"，AI 却下载并发送了 5 张
- **原因**：AI 机械套用 image-search-sender 技能中"用户要求几张就发几张"的规则，但没有正确理解用户的原始请求中明确说了"一张"
- **解决**：
  1. 必须仔细理解用户原始请求中的数量词（"一张"、"5 张"、"几张"）
  2. 下载图片时 `--limit` 参数要与用户要求的数量一致，不要默认下载 5 张
  3. 用户没说数量时默认 1 张，不要自作主张多发

### Python 版本路径修复（2026-03-09 20:05）
- **问题：** 系统默认 python3 是 3.6.8，太老了，导致 image_search.py 和 enhanced_search.py 都报错（httpx 需要 3.7+）
- **修复：** 
  - 创建了 /usr/local/bin/python3.12 符号链接指向 /root/anaconda3/bin/python3.12
  - 统一使用 Conda Python: /root/anaconda3/bin/python3
  - 修改了所有脚本 shebang 和配置文件中的 python 路径为 /root/anaconda3/bin/python3
- **验证：** python3 --version 现在返回 Python 3.12.7
- **教训：** 所有 Python 脚本必须用 `/root/anaconda3/bin/python3` 运行，不要用系统 python3（3.6.8太老）

### 信息搜索最佳实践（2026-03-09 20:05）
- **搜索工具优先级：** web_search（百炼 MCP）> enhanced_search.py > 浏览器
- **搜索策略：** 并行发起多个不同角度的查询（已做得好）
- **深度搜索：** 搜索后应使用 web_fetch 深入阅读重要文章，不要只依赖摘要
- **总结质量：** 搜索结果要整理成结构化报告，包含来源引用
