import sys
from datetime import datetime
from typing import Dict, List, Tuple, Optional

import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QMenuBar, QMenu, QAction, QToolBar, QStatusBar,
    QTextEdit, QWidget, QGridLayout, QLabel, QFileDialog, QTreeWidget,
    QTreeWidgetItem, QTableWidget, QTableWidgetItem, QPushButton,
    QHBoxLayout, QVBoxLayout, QTabWidget, QFrame, QSplitter,
    QProgressBar, QHeaderView
)
from PyQt5.QtGui import QPalette, QColor, QFont
from PyQt5.QtCore import Qt, QTimer, QSize

# -------------------------- 全局配置 --------------------------
DEFAULT_FILE_PATH = r"D:\Users\Lenovo\Documents\xwechat_files\wxid_3hrt032tafu322_0065\msg\file\2025-10\NMEA\NMEA\city_drive.txt"
HDOP_THRESHOLD = 2.0
VDOP_THRESHOLD = 1.0

# Matplotlib样式配置：高对比度科技黑
plt.style.use('dark_background')
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams['axes.facecolor'] = '#2b2b2b'
plt.rcParams['figure.facecolor'] = '#2d2d30'
plt.rcParams['grid.color'] = '#555555'
plt.rcParams['text.color'] = 'white'
plt.rcParams['axes.labelcolor'] = 'white'
plt.rcParams['xtick.color'] = 'white'
plt.rcParams['ytick.color'] = 'white'

STUDENT_INFO = ""
COURSE_ASSIGNMENT = "北斗导航原理与应用——结课大作业"


# -------------------------- UI 组件库 --------------------------

class ModernCard(QFrame):
    """美化用的卡片容器"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background-color: #333333;
                border-radius: 8px;
                border: 1px solid #4d4d4d;
            }
        """)


class StatusLED(QLabel):
    """模拟LED状态灯"""

    def __init__(self, text="未定位", color="grey"):
        super().__init__(text)
        self.setAlignment(Qt.AlignCenter)
        self.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        self.set_status(color, text)
        self.setFixedSize(100, 30)

    def set_status(self, color, text):
        color_map = {
            "grey": "#666666",
            "green": "#00e676",
            "red": "#ff5252",
            "yellow": "#ffea00"
        }
        hex_color = color_map.get(color, "#666666")
        text_color = '#000000' if color in ['green', 'yellow'] else '#ffffff'

        self.setText(text)
        self.setStyleSheet(f"""
            background-color: {hex_color};
            color: {text_color};
            border-radius: 15px;
            padding: 5px;
            font-weight: bold;
        """)


# -------------------------- 顶部信息栏组件 --------------------------
class TopInfoBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 15, 20, 15)

        # 左侧：课程标题
        self.course_label = QLabel(COURSE_ASSIGNMENT)
        self.course_label.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        self.course_label.setStyleSheet("color: #4fc3f7;")
        layout.addWidget(self.course_label)

        layout.addStretch(1)

        # 右侧：学生信息 & 时间显示
        right_layout = QVBoxLayout()
        self.student_label = QLabel(STUDENT_INFO)
        self.student_label.setAlignment(Qt.AlignRight)
        self.student_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.student_label.setStyleSheet("color: #81c784;")

        self.time_label = QLabel(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.time_label.setAlignment(Qt.AlignRight)
        self.time_label.setFont(QFont("Consolas", 10))
        self.time_label.setStyleSheet("color: #dddddd;")

        right_layout.addWidget(self.student_label)
        right_layout.addWidget(self.time_label)
        layout.addLayout(right_layout)

        self.setStyleSheet("background-color: #252526; border-bottom: 2px solid #444;")

        self.sys_timer = QTimer(self)
        self.sys_timer.timeout.connect(lambda: self.time_label.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        self.sys_timer.start(1000)


# -------------------------- 实时轨迹图组件 (关键修复) --------------------------
class TrajectoryWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        self.figure = Figure(figsize=(5, 4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.setup_axes()

        layout.addWidget(self.canvas)
        self.lats = []
        self.lons = []

    def setup_axes(self):
        self.ax.clear()
        self.ax.set_title("实时定位轨迹 (Trajectory)", fontsize=10, color='white', fontweight='bold')
        self.ax.set_xlabel("经度 (Lon)", fontsize=9, color='#dddddd')
        self.ax.set_ylabel("纬度 (Lat)", fontsize=9, color='#dddddd')
        self.ax.tick_params(colors='white', labelsize=8)
        self.ax.grid(True, alpha=0.4, color='#666666')
        self.ax.axis('equal')

        # 【核心修复】：强制调整底部边距，防止标签被裁剪
        # bottom=0.20 预留20%的高度给X轴标签
        self.figure.subplots_adjust(bottom=0.20, top=0.90, left=0.15, right=0.95)

    def update_point(self, lat, lon):
        if lat == 0 or lon == 0: return
        self.lats.append(lat)
        self.lons.append(lon)

        if len(self.lats) % 5 == 0 or len(self.lats) < 5:
            self.draw_trajectory()

    def draw_trajectory(self):
        self.ax.clear()
        self.ax.set_title("实时定位轨迹 (Trajectory)", fontsize=10, color='white', fontweight='bold')
        self.ax.plot(self.lons, self.lats, color='#00e676', linewidth=2, alpha=0.9, label='Path')

        if self.lons:
            self.ax.scatter(self.lons[0], self.lats[0], c='#2979ff', s=60, label='Start', marker='^',
                            edgecolors='white')
            self.ax.scatter(self.lons[-1], self.lats[-1], c='#ff1744', s=60, label='Current', marker='o',
                            edgecolors='white')

        self.ax.grid(True, alpha=0.4, color='#666666')
        if len(self.lons) > 1:
            self.ax.get_xaxis().get_major_formatter().set_useOffset(False)
            self.ax.get_yaxis().get_major_formatter().set_useOffset(False)

        self.ax.legend(loc='upper right', fontsize=8, facecolor='#444', edgecolor='#666', labelcolor='white')

        # 再次应用边距调整，确保绘制后不重置
        self.figure.subplots_adjust(bottom=0.20, top=0.90, left=0.15, right=0.95)

        self.canvas.draw()

    def clear(self):
        self.lats = []
        self.lons = []
        self.setup_axes()
        self.canvas.draw()


# -------------------------- NMEA全量解析模块 --------------------------
class NMEAParserWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.nmea_lines: List[str] = []
        self.current_line_index: int = 0
        self.parsed_messages: Dict[str, List[str]] = {}
        self.is_paused: bool = False
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.top_info_bar = TopInfoBar()
        main_layout.addWidget(self.top_info_bar)

        tool_container = QWidget()
        tool_container.setStyleSheet("background-color: #2d2d30; border-bottom: 1px solid #444;")
        tool_layout = QVBoxLayout(tool_container)
        tool_layout.setContentsMargins(0, 0, 0, 0)

        self.menu_bar = QMenuBar(self)
        self.menu_bar.setStyleSheet("""
            QMenuBar { background-color: #2d2d30; color: white; font-size: 10pt; }
            QMenuBar::item:selected { background-color: #444; }
        """)
        tool_layout.addWidget(self.menu_bar)
        self.init_menu_bar()

        self.tool_bar = QToolBar(self)
        self.tool_bar.setIconSize(QSize(24, 24))
        tool_layout.addWidget(self.tool_bar)
        self.init_tool_bar()

        main_layout.addWidget(tool_container)

        self.central_widget = QWidget()
        main_layout.addWidget(self.central_widget, 1)
        self.init_splitter_layout()

        self.status_bar = QStatusBar(self)
        self.status_bar.setStyleSheet("color: white; background-color: #007acc; font-weight: bold;")
        main_layout.addWidget(self.status_bar)
        self.status_bar.showMessage("系统就绪 | 请加载文件")

        self.playback_timer = QTimer(self)
        self.playback_timer.timeout.connect(self.process_next_line)
        self.playback_timer.setInterval(200)

    def init_menu_bar(self):
        file_menu = QMenu("文件(&F)", self)
        file_menu.setStyleSheet(
            "QMenu { background-color: #333; color: white; border: 1px solid #555; } QMenu::item:selected { background-color: #555; }")
        self.open_action = QAction("📂 打开NMEA文件", self)
        self.open_action.triggered.connect(self.open_file)
        file_menu.addAction(self.open_action)
        self.menu_bar.addMenu(file_menu)

        playback_menu = QMenu("控制(&C)", self)
        playback_menu.setStyleSheet(file_menu.styleSheet())
        self.start_action = QAction("▶ 开始回放", self)
        self.stop_action = QAction("⏹ 停止回放", self)
        self.start_action.triggered.connect(self.start_playback)
        self.stop_action.triggered.connect(self.stop_playback)
        self.stop_action.setEnabled(False)
        playback_menu.addAction(self.start_action)
        playback_menu.addAction(self.stop_action)
        self.menu_bar.addMenu(playback_menu)

        help_menu = QMenu("帮助(&H)", self)
        help_menu.setStyleSheet(file_menu.styleSheet())
        help_menu.addAction("关于", self.show_about)
        self.menu_bar.addMenu(help_menu)

    def init_tool_bar(self):
        self.pause_button = QPushButton("暂停")
        self.pause_button.setCheckable(True)
        self.pause_button.setFixedWidth(80)
        self.pause_button.setStyleSheet("""
            QPushButton { background-color: #444; color: white; border: 1px solid #666; border-radius: 3px; padding: 3px; }
            QPushButton:checked { background-color: #d32f2f; border: 1px solid #ff5252; }
            QPushButton:hover { background-color: #555; }
        """)
        self.pause_button.clicked.connect(self.toggle_pause)
        self.pause_button.setEnabled(False)
        self.tool_bar.addWidget(self.pause_button)

        self.tool_bar.addSeparator()

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setStyleSheet("""
            QProgressBar { border: 1px solid #666; border-radius: 4px; text-align: center; color: white; background-color: #333; }
            QProgressBar::chunk { background-color: #007acc; border-radius: 3px; }
        """)
        self.tool_bar.addWidget(self.progress_bar)

        self.progress_label = QLabel(" 0/0 ")
        self.progress_label.setStyleSheet("font-family: Consolas; color: white; font-size: 10pt;")
        self.tool_bar.addWidget(self.progress_label)

        self.tool_bar.addSeparator()
        self.tool_bar.addWidget(QLabel(" 速度: "))
        self.speed_btn = QPushButton("x1")
        self.speed_btn.setFixedWidth(50)
        self.speed_btn.setStyleSheet(self.pause_button.styleSheet())
        self.speed_btn.clicked.connect(self.change_speed)
        self.tool_bar.addWidget(self.speed_btn)
        self.current_speed = 1

    def change_speed(self):
        speeds = [1, 2, 5, 10, 50]
        try:
            idx = speeds.index(self.current_speed)
            self.current_speed = speeds[(idx + 1) % len(speeds)]
        except:
            self.current_speed = 1
        self.speed_btn.setText(f"x{self.current_speed}")
        interval = max(1, int(200 / self.current_speed))
        self.playback_timer.setInterval(interval)

    def init_splitter_layout(self):
        self.nmea_text_edit = QTextEdit()
        self.nmea_text_edit.setReadOnly(True)
        self.nmea_text_edit.setStyleSheet("""
            background-color: #1e1e1e; 
            color: #00e676; 
            font-family: Consolas; 
            font-size: 10pt; 
            border: none;
        """)

        left_card = ModernCard()
        left_layout = QVBoxLayout(left_card)
        left_header = QLabel("📥 NMEA 原始数据流")
        left_header.setStyleSheet("font-weight: bold; color: #ffffff; font-size: 11pt;")
        left_layout.addWidget(left_header)
        left_layout.addWidget(self.nmea_text_edit)

        mid_widget = QWidget()
        mid_layout = QVBoxLayout(mid_widget)
        mid_layout.setContentsMargins(0, 0, 0, 0)

        info_card = ModernCard()
        info_layout = QGridLayout(info_card)
        info_layout.setSpacing(15)

        self.fix_led = StatusLED("No Fix", "grey")
        info_layout.addWidget(QLabel("定位状态:", styleSheet="color: white; font-size: 11pt;"), 0, 0)
        info_layout.addWidget(self.fix_led, 0, 1)

        labels = [
            ("纬度 (Lat):", "N/A", "color: #40c4ff; font-weight: bold; font-size: 13pt;"),
            ("经度 (Lon):", "N/A", "color: #40c4ff; font-weight: bold; font-size: 13pt;"),
            ("高度 (Alt):", "N/A", "color: #ffd740; font-size: 12pt;"),
            ("卫星数 (Sats):", "0", "color: #69f0ae; font-size: 12pt;"),
            ("UTC 时间:", "N/A", "color: white; font-family: Consolas; font-size: 11pt;"),
            ("北京时间:", "N/A", "color: white; font-family: Consolas; font-size: 11pt;")
        ]
        self.info_labels = {}

        row = 1
        for title, default, style in labels:
            lbl_title = QLabel(title)
            lbl_title.setStyleSheet("color: #e0e0e0; font-size: 11pt;")
            lbl_val = QLabel(default)
            lbl_val.setStyleSheet(style)
            self.info_labels[title.split('(')[0].strip().replace(':', '')] = lbl_val
            info_layout.addWidget(lbl_title, row, 0)
            info_layout.addWidget(lbl_val, row, 1)
            row += 1

        mid_layout.addWidget(info_card)

        traj_card = ModernCard()
        traj_layout = QVBoxLayout(traj_card)
        self.trajectory_plot = TrajectoryWidget()
        traj_layout.addWidget(self.trajectory_plot)
        mid_layout.addWidget(traj_card, 1)

        right_splitter = QSplitter(Qt.Vertical)

        tree_style = """
            QTreeWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #555;
                font-size: 10pt;
            }
            QTreeWidget::item:hover { background-color: #444; }
            QTreeWidget::item:selected { background-color: #007acc; color: white; }
            QHeaderView::section { background-color: #444; color: white; padding: 4px; }
        """
        self.message_tree = QTreeWidget()
        self.message_tree.setHeaderLabel("消息类型")
        self.message_tree.setStyleSheet(tree_style)

        table_style = """
            QTableWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                gridline-color: #555;
                border: 1px solid #555;
                font-size: 10pt;
            }
            QTableWidget::item { padding: 5px; }
            QTableWidget::item:selected { background-color: #007acc; }
            QHeaderView::section { background-color: #444; color: white; padding: 4px; border: none; }
        """
        self.message_table = QTableWidget(0, 2)
        self.message_table.setHorizontalHeaderLabels(["字段", "解析值"])
        self.message_table.horizontalHeader().setStretchLastSection(True)
        self.message_table.verticalHeader().setVisible(False)
        self.message_table.setStyleSheet(table_style)

        right_splitter.addWidget(self.message_tree)
        right_splitter.addWidget(self.message_table)

        right_card = ModernCard()
        right_layout = QVBoxLayout(right_card)
        right_header = QLabel("📋 协议解析详情")
        right_header.setStyleSheet("font-weight: bold; color: #ffffff; font-size: 11pt;")
        right_layout.addWidget(right_header)
        right_layout.addWidget(right_splitter)

        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.addWidget(left_card)
        self.main_splitter.addWidget(mid_widget)
        self.main_splitter.addWidget(right_card)
        self.main_splitter.setStretchFactor(0, 2)
        self.main_splitter.setStretchFactor(1, 3)
        self.main_splitter.setStretchFactor(2, 2)

        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addWidget(self.main_splitter)

        self.message_tree.itemClicked.connect(self.display_message_details)

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "打开NMEA文件", "", "Text Files (*.txt);;All Files (*.*)")
        if not file_path: return
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                self.nmea_lines = [line.strip() for line in f if line.strip()]
            self.reset_state()
            self.status_bar.showMessage(f"已加载: {file_path} | 总行数: {len(self.nmea_lines)}")
            self.progress_label.setText(f" 0/{len(self.nmea_lines)}")
            self.progress_bar.setRange(0, len(self.nmea_lines))
            self.start_action.setEnabled(True)
        except Exception as e:
            self.status_bar.showMessage(f"错误: {str(e)}")

    def reset_state(self):
        self.current_line_index = 0
        self.parsed_messages.clear()
        self.nmea_text_edit.clear()
        self.message_tree.clear()
        self.message_table.setRowCount(0)
        self.trajectory_plot.clear()
        self.fix_led.set_status("grey", "No Fix")
        for lbl in self.info_labels.values(): lbl.setText("N/A")
        self.progress_bar.setValue(0)

    def start_playback(self):
        if not self.nmea_lines: return
        self.is_paused = False
        self.pause_button.setText("暂停")
        self.pause_button.setEnabled(True)
        self.playback_timer.start()
        self.start_action.setEnabled(False)
        self.stop_action.setEnabled(True)

    def stop_playback(self):
        self.playback_timer.stop()
        self.is_paused = False
        self.start_action.setEnabled(True)
        self.stop_action.setEnabled(False)
        self.pause_button.setEnabled(False)
        self.status_bar.showMessage("回放已停止")

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.playback_timer.stop()
            self.pause_button.setText("继续")
        else:
            self.playback_timer.start()
            self.pause_button.setText("暂停")

    def process_next_line(self):
        if self.current_line_index >= len(self.nmea_lines):
            self.stop_playback()
            self.status_bar.showMessage("回放完成")
            return

        line = self.nmea_lines[self.current_line_index]
        self.current_line_index += 1
        self.nmea_text_edit.append(line)
        sb = self.nmea_text_edit.verticalScrollBar()
        sb.setValue(sb.maximum())

        if self.validate_nmea(line):
            self.parse_nmea(line)
            self.update_message_tree()

        self.progress_bar.setValue(self.current_line_index)
        self.progress_label.setText(f" {self.current_line_index}/{len(self.nmea_lines)}")

    def validate_nmea(self, line: str) -> bool:
        if not line.startswith('$') or '*' not in line: return False
        try:
            data, csum = line.split('*')
            calc_sum = 0
            for char in data[1:]: calc_sum ^= ord(char)
            return int(csum[:2], 16) == calc_sum
        except:
            return False

    def parse_nmea(self, line: str):
        parts = line.split('*')[0].split(',')
        if len(parts) < 2: return
        head = parts[0]
        msg_type = head[3:]
        self.parsed_messages[head] = parts

        if msg_type == 'GGA' and len(parts) > 10:
            if parts[1]:
                t = parts[1]
                self.info_labels['UTC 时间'].setText(f"{t[:2]}:{t[2:4]}:{t[4:6]}")
                try:
                    h = int(t[:2]) + 8
                    if h >= 24: h -= 24
                    self.info_labels['北京时间'].setText(f"{h:02d}:{t[2:4]}:{t[4:6]}")
                except:
                    pass

            fix_q = parts[6]
            if fix_q == '0':
                self.fix_led.set_status('grey', '无效定位')
            elif fix_q == '1':
                self.fix_led.set_status('green', '单点定位')
            elif fix_q == '2':
                self.fix_led.set_status('green', '差分定位')
            elif fix_q in ['4', '5']:
                self.fix_led.set_status('yellow', 'RTK')

            self.info_labels['卫星数'].setText(parts[7])
            if parts[9]: self.info_labels['高度'].setText(f"{parts[9]} m")

            lat, lon = self._parse_coord(parts[2], parts[3], parts[4], parts[5])
            if lat and lon:
                self.info_labels['纬度'].setText(f"{lat:.6f}°")
                self.info_labels['经度'].setText(f"{lon:.6f}°")
                self.trajectory_plot.update_point(lat, lon)
        elif msg_type == 'RMC' and len(parts) > 9:
            lat, lon = self._parse_coord(parts[3], parts[4], parts[5], parts[6])
            if lat and lon and self.info_labels['纬度'].text() == "N/A":
                self.trajectory_plot.update_point(lat, lon)

    def _parse_coord(self, lat_s, lat_d, lon_s, lon_d) -> Tuple[Optional[float], Optional[float]]:
        try:
            if not (lat_s and lon_s): return None, None
            lat = float(lat_s[:2]) + float(lat_s[2:]) / 60.0
            if lat_d == 'S': lat = -lat
            lon = float(lon_s[:3]) + float(lon_s[3:]) / 60.0
            if lon_d == 'W': lon = -lon
            return lat, lon
        except:
            return None, None

    def update_message_tree(self):
        self.message_tree.clear()
        groups = {}
        for head, parts in self.parsed_messages.items():
            mtype = head[3:]
            if mtype not in groups:
                root = QTreeWidgetItem(self.message_tree, [mtype])
                root.setFont(0, QFont("Microsoft YaHei", 10, QFont.Bold))
                groups[mtype] = root
            item = QTreeWidgetItem(groups[mtype], [head])
            item.setData(0, Qt.UserRole, head)
        self.message_tree.expandAll()

    def display_message_details(self, item, col):
        head = item.data(0, Qt.UserRole)
        if not head or head not in self.parsed_messages: return
        data = self.parsed_messages[head]
        self.message_table.setRowCount(len(data))
        for i, val in enumerate(data):
            self.message_table.setItem(i, 0, QTableWidgetItem(f"Field {i}"))
            self.message_table.setItem(i, 1, QTableWidgetItem(val))

    def show_about(self):
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.about(self, "关于", f"<h3>{COURSE_ASSIGNMENT}</h3><p>{STUDENT_INFO}</p>")


# -------------------------- DOP监控模块 --------------------------
class DOPMonitorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.hdop_data, self.vdop_data, self.indices = [], [], []
        self.alert_hold_steps = 0
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.top_bar = TopInfoBar()
        layout.addWidget(self.top_bar)

        ctrl_card = ModernCard()
        ctrl_layout = QHBoxLayout(ctrl_card)
        self.path_edit = QLabel(DEFAULT_FILE_PATH)
        self.path_edit.setStyleSheet("background: #222; color: #ddd; padding: 5px; border-radius: 4px;")
        self.path_edit.setMaximumHeight(30)

        btn_style = """
            QPushButton { background-color: #3f51b5; color: white; border-radius: 4px; padding: 6px 15px; font-weight: bold; }
            QPushButton:hover { background-color: #5c6bc0; }
            QPushButton:disabled { background-color: #444; color: #777; }
        """
        btn_load = QPushButton("📂 选择文件")
        btn_load.setStyleSheet(btn_style)
        btn_load.clicked.connect(self.load_file)

        self.btn_start = QPushButton("▶ 开始监控")
        self.btn_start.setStyleSheet(btn_style.replace("#3f51b5", "#009688"))
        self.btn_start.clicked.connect(self.start_mon)

        self.btn_stop = QPushButton("⏹ 停止")
        self.btn_stop.setStyleSheet(btn_style.replace("#3f51b5", "#f44336"))
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_mon)

        ctrl_layout.addWidget(QLabel("数据源:", styleSheet="color:white;"))
        ctrl_layout.addWidget(self.path_edit, 1)
        ctrl_layout.addWidget(btn_load)
        ctrl_layout.addWidget(self.btn_start)
        ctrl_layout.addWidget(self.btn_stop)
        layout.addWidget(ctrl_card)

        chart_card = ModernCard()
        chart_layout = QVBoxLayout(chart_card)
        self.fig = Figure(figsize=(8, 5), dpi=100)
        self.canvas = FigureCanvas(self.fig)
        self.ax = self.fig.add_subplot(111)
        chart_layout.addWidget(self.canvas)
        layout.addWidget(chart_card, 1)

        self.alert_label = QLabel("系统就绪 - 等待开始")
        self.alert_label.setAlignment(Qt.AlignCenter)
        self.alert_label.setStyleSheet(
            "background-color: #222; color: white; padding: 10px; border-radius: 5px; font-size: 12pt; font-weight: bold;")
        layout.addWidget(self.alert_label)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_plot)
        self.lines = []
        self.idx = 0

    def load_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择文件", "", "Text (*.txt)")
        if path: self.path_edit.setText(path)

    def start_mon(self):
        try:
            with open(self.path_edit.text(), 'r', encoding='utf-8', errors='ignore') as f:
                self.lines = f.readlines()
            self.idx = 0
            self.hdop_data.clear()
            self.vdop_data.clear()
            self.indices.clear()
            self.alert_hold_steps = 0
            self.timer.start(50)
            self.btn_start.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.alert_label.setText("正在监控...")
            self.alert_label.setStyleSheet(
                "background-color: #1b5e20; color: white; padding: 10px; border-radius: 5px; font-size: 12pt; font-weight: bold;")
        except Exception as e:
            self.alert_label.setText(f"错误: {e}")

    def stop_mon(self):
        self.timer.stop()
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)

    def update_plot(self):
        batch_size = 10
        current_max_h = 0.0
        current_max_v = 0.0

        for _ in range(batch_size):
            if self.idx >= len(self.lines):
                self.stop_mon()
                self.alert_label.setText("监控完成")
                return
            line = self.lines[self.idx]
            self.idx += 1
            if "$GNGSA" in line or "$GPGSA" in line:
                parts = line.split(',')
                try:
                    if len(parts) >= 17:
                        h = float(parts[-3])
                        v = float(parts[-2])
                        self.hdop_data.append(h)
                        self.vdop_data.append(v)
                        self.indices.append(self.idx)
                        current_max_h = max(current_max_h, h)
                        current_max_v = max(current_max_v, v)
                except:
                    pass

        self.ax.clear()
        show_n = 300
        xs = self.indices[-show_n:]
        ys_h = self.hdop_data[-show_n:]
        ys_v = self.vdop_data[-show_n:]

        self.ax.plot(xs, ys_h, label='HDOP', color='#29b6f6', linewidth=2)
        self.ax.fill_between(xs, ys_h, alpha=0.2, color='#29b6f6')
        self.ax.plot(xs, ys_v, label='VDOP', color='#66bb6a', linewidth=2)
        self.ax.fill_between(xs, ys_v, alpha=0.2, color='#66bb6a')

        self.ax.axhline(HDOP_THRESHOLD, color='#ff5252', linestyle='--', label=f'HDOP Lim ({HDOP_THRESHOLD})')
        self.ax.axhline(VDOP_THRESHOLD, color='#ffa726', linestyle='--', label=f'VDOP Lim ({VDOP_THRESHOLD})')

        self.ax.set_title("精度因子实时监测 (DOP Monitor)", color='white', fontsize=12, fontweight='bold')
        self.ax.legend(loc='upper right', facecolor='#333', edgecolor='#555', labelcolor='white')
        self.ax.grid(True, alpha=0.2)
        self.canvas.draw()

        if current_max_h > HDOP_THRESHOLD or current_max_v > VDOP_THRESHOLD:
            msg = "⚠️ 警告："
            if current_max_h > HDOP_THRESHOLD:
                msg += f"HDOP({current_max_h:.2f} > {HDOP_THRESHOLD}) "
            if current_max_v > VDOP_THRESHOLD:
                msg += f"VDOP({current_max_v:.2f} > {VDOP_THRESHOLD}) "

            self.alert_label.setText(msg)
            self.alert_label.setStyleSheet(
                "background-color: #b71c1c; color: white; padding: 10px; border-radius: 5px; font-size: 12pt; font-weight: bold;")
            self.alert_hold_steps = 40

        elif self.alert_hold_steps > 0:
            self.alert_hold_steps -= 1

        else:
            self.alert_label.setText("✅ 系统正常 - 精度在阈值范围内")
            self.alert_label.setStyleSheet(
                "background-color: #1b5e20; color: white; padding: 10px; border-radius: 5px; font-size: 12pt; font-weight: bold;")


# -------------------------- 主窗口 --------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{COURSE_ASSIGNMENT} - {STUDENT_INFO}")
        self.resize(1440, 900)

        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)
        self.tab_widget.addTab(NMEAParserWidget(), "📡 NMEA 全量解析与轨迹")
        self.tab_widget.addTab(DOPMonitorWidget(), "📈 DOP 精度质量监控")

        # 关键修复：增加标签页宽度 (260px)
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e1e; }
            QTabWidget::pane { border: none; background: #1e1e1e; }
            QTabBar::tab {
                background: #2d2d30;
                color: #aaaaaa;
                padding: 10px 20px;
                margin-right: 2px;
                font-size: 11pt;
                font-weight: bold;
                min-width: 260px; 
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            QTabBar::tab:selected {
                background: #007acc;
                color: white;
            }
            QTabBar::tab:hover {
                background: #3e3e42;
            }
            QSplitter::handle { background-color: #444; }
        """)


if __name__ == "__main__":
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    p = QPalette()
    p.setColor(QPalette.Window, QColor(30, 30, 30))
    p.setColor(QPalette.WindowText, Qt.white)
    p.setColor(QPalette.Base, QColor(43, 43, 43))
    p.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
    p.setColor(QPalette.ToolTipBase, Qt.white)
    p.setColor(QPalette.ToolTipText, Qt.white)
    p.setColor(QPalette.Text, Qt.white)
    p.setColor(QPalette.Button, QColor(53, 53, 53))
    p.setColor(QPalette.ButtonText, Qt.white)
    p.setColor(QPalette.BrightText, Qt.red)
    p.setColor(QPalette.Link, QColor(42, 130, 218))
    p.setColor(QPalette.Highlight, QColor(42, 130, 218))
    p.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(p)

    app.setFont(QFont("Microsoft YaHei", 9))
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())