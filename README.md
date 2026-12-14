# DupePeek 🔎

**找出重复文件，保留每一份原件。** A tiny, read-only duplicate file finder.

DupePeek 是一个零第三方依赖的 Python 命令行工具。先按大小筛选，再流式计算 SHA-256，找出内容一致的文件。适合检查下载目录、素材备份和文档副本。

## 快速开始

需要 Python 3.9 或更高版本，支持 macOS、Linux 和 Windows。

```sh
git clone https://github.com/ZhangJiafan999/dupepeek.git
cd dupepeek
python3 dupepeek.py /path/to/folder
```

Windows 可将 `python3` 替换为 `py`。

```sh
# 只检查至少 1 MiB 的文件
python3 dupepeek.py /path/to/folder --min-size 1048576

# 输出 JSON（报告应保存到被扫描目录之外）
python3 dupepeek.py /path/to/folder --json > report.json

# 包括空文件（默认跳过）
python3 dupepeek.py /path/to/folder --min-size 0
```

示例输出：

```text
Group 1: 5 bytes each
  "hello.txt"
  "backup/hello.txt"
1 duplicate groups; 5 redundant bytes
```

## 特点与边界

- 只读取文件，不删除、不移动、不联网。
- 递归扫描，包括隐藏文件；跳过符号链接，同一硬链接实体只计一次。
- 以 1 MiB 块读取文件，避免把大文件整个装进内存；文件列表仍占用内存。
- 权限错误和扫描中检测到的文件变化会记录在 `errors`，尽可能继续扫描。
- 建议扫描暂时没有写入操作的目录。结果不是原子快照，不能作为自动删除依据。
- 重复判定基于大小和 SHA-256；不执行额外的逐字节比对。
- `duplicate_bytes` 是保留每组一份后的逻辑冗余字节数，不代表实际可释放磁盘空间。
- 退出码：`0` 完成（包括发现重复），`1` 部分文件扫描失败，`2` 参数或目录错误。

## 开发

```sh
python3 -m unittest discover -s tests -v
```

欢迎提交 Issue 和 Pull Request。修复问题时请附最小复现和相关测试。

## License

MIT — 可使用、修改和分发，保留许可证及版权声明。
