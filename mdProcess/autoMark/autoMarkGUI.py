#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Markdown 自动编号工具 - PyQt5 图形界面版
支持：
  - 选择输入文件/目录
  - 选择输出路径
  - 预览、备份、覆盖选项
  - 显示处理结果
"""

import sys
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QFileDialog,
    QCheckBox, QTextEdit, QMessageBox, QGroupBox, QFormLayout
)
from PyQt5.QtCore import Qt
import re
import argparse
from pathlib import Path

# =============================================
# 核心：正则匹配文档中编号并修改（最多支持6级）
# =============================================

def auto_number_lines(lines: list) -> list:
    level_count = [0] * 6  # 支持最多 6 级标题
    new_lines = []
    
    for line in lines:
        match = re.match(r'^(\#{1,6})\s+(.+)$', line.strip())
        if not match:
            new_lines.append(line)
            continue

        level = len(match.group(1))
        raw_title = match.group(2).strip()

        # ✅ 修复：只重置子级（更高层级）
        for i in range(level, 6):
            level_count[i] = 0

        level_count[level - 1] += 1

        # 构建编号
        number_parts = [str(level_count[i]) for i in range(level)]
        number_str = '.'.join(number_parts)

        # 清理旧编号（支持无空格）
        clean_title = re.sub(r'^\d+(\.\d+)*\.?\s*', '', raw_title)

        # ✅ 修复：不要加多余的点！
        new_title = f"{number_str} {clean_title}"
        new_line = f"{'#' * level} {new_title}\n"
        new_lines.append(new_line)

    return new_lines


def process_file(input_path: Path, output_path: Path, backup: bool = False, overwrite: bool = True):
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        new_lines = auto_number_lines(lines)

        if backup and input_path.exists():
            bak_path = input_path.with_suffix(input_path.suffix + '.bak')
            with open(bak_path, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            print(f"💾 已备份：{input_path} → {bak_path}")

        if overwrite or not output_path.exists():
            with open(output_path, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            return True, f"✅ 处理完成：{input_path.name}"
        else:
            return False, f"⚠️ 跳过：{output_path} 已存在"
    except Exception as e:
        return False, f"❌ 处理失败 {input_path}: {e}"


def process_directory(root_dir: Path, dry_run: bool = False, backup: bool = False, overwrite: bool = True):
    md_files = list(root_dir.rglob("*.md"))
    if not md_files:
        return False, "🔍 未找到任何 .md 文件"

    total_files = len(md_files)
    processed_count = 0
    results = []

    for file_path in md_files:
        if file_path.name in ["README.md", "LICENSE.md"]:
            continue
        if "_drafts/" in str(file_path) or ".git" in str(file_path):
            continue

        # ✅ 修复：如果输出路径是目录，则用该目录作为输出根
        output_dir = Path(self.output_line.text().strip()) if self.output_line.text().strip() else root_dir
        if not output_dir.exists():
            output_dir.mkdir(parents=True, exist_ok=True)

        # ✅ 输出文件路径：使用相对路径 + 新后缀
        relative_path = file_path.relative_to(root_dir)
        output_path = output_dir / relative_path.with_suffix(".numbered.md")

        # ✅ 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            new_lines = auto_number_lines(lines)

            if dry_run:
                preview = "\n".join(new_lines[:5])
                results.append(f"📝 预览（{file_path.name}）:\n{preview}\n...")
            else:
                if not overwrite:
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(output_path, 'w', encoding='utf-8') as f:
                        f.writelines(new_lines)
                else:
                    if backup:
                        bak_path = file_path.with_suffix(file_path.suffix + '.bak')
                        if not bak_path.exists():
                            with open(bak_path, 'w', encoding='utf-8') as f:
                                f.writelines(lines)
                            results.append(f"💾 已备份：{file_path} → {bak_path}")
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.writelines(new_lines)
                processed_count += 1

        except Exception as e:
            results.append(f"❌ 处理失败 {file_path}: {e}")

    summary = f"📊 总结：\n   扫描文件数：{total_files}\n   已处理文件：{processed_count}"
    if dry_run:
        summary += "\n   模式：预览（未写入）"
    else:
        summary += f"\n   输出路径：{'覆盖原文件' if overwrite else '生成新文件'}"

    return True, "\n".join(results) + "\n" + summary


# ================================
# 主 GUI 窗口
# ================================

class MarkdownNumbererApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Markdown 自动编号工具")
        self.resize(600, 500)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # === 输入路径 ===
        input_group = QGroupBox("输入文件/目录")
        input_layout = QHBoxLayout()
        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText("选择 .md 文件或文件夹...")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_input)
        input_layout.addWidget(self.input_line)
        input_layout.addWidget(browse_btn)
        input_group.setLayout(input_layout)

        # === 输出路径（可选）===
        output_group = QGroupBox("输出路径（可选）")
        output_layout = QHBoxLayout()
        self.output_line = QLineEdit()
        self.output_line.setPlaceholderText("选择输出文件或目录（可选）")
        output_browse_btn = QPushButton("浏览...")
        output_browse_btn.clicked.connect(self.browse_output)
        output_layout.addWidget(self.output_line)
        output_layout.addWidget(output_browse_btn)
        output_group.setLayout(output_layout)

        # === 选项 ===
        option_group = QGroupBox("处理选项")
        option_layout = QVBoxLayout()
        self.dry_run_cb = QCheckBox("预览（不写入）")
        self.backup_cb = QCheckBox("备份原文件")
        self.overwrite_cb = QCheckBox("覆盖原文件（默认）")
        self.overwrite_cb.setChecked(True)
        option_layout.addWidget(self.dry_run_cb)
        option_layout.addWidget(self.backup_cb)
        option_layout.addWidget(self.overwrite_cb)
        option_group.setLayout(option_layout)

        # === 按钮 ===
        button_layout = QHBoxLayout()
        self.process_btn = QPushButton("✅ 处理")
        self.process_btn.clicked.connect(self.process)
        self.clear_btn = QPushButton("🧹 清空")
        self.clear_btn.clicked.connect(self.clear_all)
        button_layout.addStretch()
        button_layout.addWidget(self.process_btn)
        button_layout.addWidget(self.clear_btn)

        # === 输出日志 ===
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("background-color: #f0f0f0; font-family: 'Consolas', monospace;")

        # === 添加到主布局 ===
        layout.addWidget(input_group)
        layout.addWidget(output_group)
        layout.addWidget(option_group)
        layout.addLayout(button_layout)
        layout.addWidget(QLabel("📝 输出日志："))
        layout.addWidget(self.log_text)

        self.setLayout(layout)

    def browse_input(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Markdown 文件", "", "Markdown Files (*.md);;All Files (*)"
        )
        if path:
            self.input_line.setText(path)

    def browse_output(self):
        path = QFileDialog.getExistingDirectory(
            self, "选择输出目录", ""
        )
        if path:
            self.output_line.setText(path)

    def clear_all(self):
        self.input_line.clear()
        self.output_line.clear()
        self.dry_run_cb.setChecked(False)
        self.backup_cb.setChecked(False)
        self.overwrite_cb.setChecked(True)
        self.log_text.clear()

    def process(self):
        input_path = Path(self.input_line.text().strip())
        if not input_path.exists():
            QMessageBox.critical(self, "错误", "输入路径不存在！")
            return

        dry_run = self.dry_run_cb.isChecked()
        backup = self.backup_cb.isChecked()
        overwrite = self.overwrite_cb.isChecked()

        # ✅ 获取输出目录（如果用户填写了）
        output_dir = None
        if self.output_line.text().strip():
            output_dir = Path(self.output_line.text().strip())
            if not output_dir.exists():
                QMessageBox.warning(self, "警告", f"输出路径不存在：{output_dir}")
                return

        try:
            self.log_text.clear()
            self.log_text.append("⏳ 正在处理...\n")

            if input_path.is_file():
                if output_dir is None:
                    output_path = input_path.with_suffix(".numbered.md")
                else:
                    output_path = output_dir / input_path.name
                    output_path = output_path.with_suffix(".numbered.md")

                success, msg = process_file(input_path, output_path, backup, overwrite)
            elif input_path.is_dir():
                success, msg = process_directory(
                    root_dir=input_path,
                    dry_run=dry_run,
                    backup=backup,
                    overwrite=overwrite
                )
            else:
                raise ValueError("输入路径无效")

            self.log_text.append(msg)

            if success:
                QMessageBox.information(self, "成功", "处理完成！")
            else:
                QMessageBox.warning(self, "警告", msg)

        except Exception as e:
            QMessageBox.critical(self, "错误", f"处理失败：{e}")
            self.log_text.append(f"❌ 错误：{e}")


# ================================
# 主函数
# ================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MarkdownNumbererApp()
    window.show()
    sys.exit(app.exec())