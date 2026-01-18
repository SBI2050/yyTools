# autoMarkGUI



## introduction

为 Markdown 文件自动添加章节编号：
    # → 1
    ## → 1.1
    ### → 1.1.1
    #### → 1.1.1.1

支持：
  - 同级标题递增（1, 2, 3）
  - 子级从 1 开始，重置
  - 强制更新编号（忽略旧编号）
  - 批量处理、备份、预览

## build

可以执行如下命令编译可执行程序：
``` Terminal
pyinstaller --onefile --windowed --name="Markdown编号工具" autoMarkGUI.py
```

## release

对于源码版本，可通过
``` Terminal
python autoMark.py input.md -o output.md
```
生成重编号文档；

也可以在 release 下找到已编译的可执行程序。
