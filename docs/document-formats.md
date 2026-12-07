# 文档能力：PDF文本层与Word正文表格

2026-12-07。先在实际界面上传两页PDF、带预算表的DOCX和一份纯图片PDF。旧实现对三者全部报UTF-8解码错误。更换正式文档工具后，重新读取同一批上传文件，PDF和Word成功，扫描件明确报告需要OCR，未编造其内容。

## 选型依据

- PDF使用锁定的 `pypdf==7.3.0`。其[官方说明](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)提供文本层和layout模式，也明确纯图片扫描件需要OCR。它不是视觉模型，不能据此宣称能理解图表或还原任意多栏阅读顺序。
- Word使用 `python-docx==1.2.0` 的[公开接口](https://python-docx.readthedocs.io/en/latest/api/document.html#docx.document.Document.iter_inner_content)，按文档顺序遍历段落和表格；没有把所有段落先拼接、再把表格挪到文末。
- 解析位于正式 `openmuse/document_tools.py`，通过已授权工作区读取文件字节，不需要Shell、Word桌面软件或在执行节点安装解析器。CPU解析移入工作线程，模型供应商仍可替换。

## 实测链路

Flutter手机尺寸页面一次上传三份文件 → 正式 `read_document` → 当前开发助手根据提取结果规划 → `save_document`保存并读回 → `share_file` → 页面下载并与Mac文件核对。输出1740字节，两页PDF的页码和Word表格行序已检查，页面异常0。

![真实页面与可下载结果](assets/document-formats/result-mobile.png)

[结果记录](assets/document-formats/result.json) · [生成的核对文档](assets/document-formats/文档核对.md)。本次保留旧版本失败和扫描件不能读取的真实步骤，未清理成假成功截图。规划是当前开发助手协作，不是独立API评测，实体手机仍未验收。

## 明确支持范围

- UTF-8文本、Markdown：保持原有返回行为。
- PDF：读取文本层，标记每页页码；默认最多20页，返回总页数和续读提示，可通过 `page_start`、`page_end` 继续。实际分页检查验证了第1页不混入第2页的人员信息。
- DOCX：正文段落和表格，保持顺序。内嵌图片、脚注/尾注及修订存在时，提示提取不完整；不声称进行了完整排版或修订审阅。
- 纯图片PDF：当前需要OCR或人工查看；无法提取时明确失败。混合PDF的无文本页会逐页标记。
- 加密PDF需先提供解锁版本。旧DOC、PPT/PPTX、XLS/XLSX尚不支持；不把文件上传成功当成内容已经读懂。

单文件读取上限20MiB，与当前上传上限一致；文件过大时底层读取明确拒绝，不返回截断的二进制文件。输出仍为文本/Markdown，尚未新增Word/PDF生成工具。

## 复现

安装 `experiments/requirements-demo.txt`（增加pypdf和python-docx）并应用第9份补丁。格式输入位于 `experiments/fixtures/document-formats/`，均为自制模拟材料。已渲染检查PDF全部页面及DOCX页面；检查时通过任务级字体配置解决本机渲染器缺少中文字体的问题，没有修改系统字体或软件输入文件。

```sh
/path/to/SDK/.venv/bin/python experiments/check_document_formats.py /path/to/SDK
/path/to/SDK/.venv/bin/python experiments/probe_document_formats_ui.py
```

第二条需要现有隔离测试账号与已配对执行端，并由开发助手处理规划队列。测试不包含预置模型回答。PDF分页、DOCX顺序、扫描件提示和UTF-8兼容检查均已实际运行。
