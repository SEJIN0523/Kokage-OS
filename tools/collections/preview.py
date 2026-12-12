"""Optional personalisation and preview, no autostart or privileged operations."""
import json
import os
from pathlib import Path
import sys
try:
    from PyQt6 import QtCore as Q, QtGui as G, QtWidgets as W
except ImportError:
    from PyQt5 import QtCore as Q, QtGui as G, QtWidgets as W

ROOT = Path(__file__).resolve().parents[2]
SHARE = ROOT / 'share'
namespace='kokage-collections' if Path(__file__).with_name('azure.py').is_file() else 'kokage'
sys.path.insert(0,str(ROOT/'lib'/namespace))
import azure
azure.SHARE = SHARE / namespace / 'azure'
THEMES = json.loads((SHARE/namespace/'design/kokage-themes.json').read_bytes())
HOME = Path.home()


def preferences():
    path=HOME/'.config/kokage/azure.json'
    return json.loads(path.read_bytes()) if path.exists() else {}


def color_set(family, mode):
    return next(e for e in THEMES['families'] if e['id']==family)['variants'][mode]['colors']


def style(widget, family, mode, extra=''):
    c=color_set(family, mode)
    widget.setStyleSheet("""
    QWidget {background:%(surface)s;color:%(text)s;font-family:'Pretendard Variable','Noto Sans CJK KR';font-size:15px}
    #sidebar, #sidebar * {background:%(window)s}
    QLabel#title {font-size:23px;font-weight:600}
    QLabel#muted {color:%(textSub)s;font-size:13px}
    QToolButton, QPushButton, QComboBox, QLineEdit {border:1px solid %(border)s; padding:8px 13px;border-radius:8px}
    QPushButton:hover, QToolButton:hover, QComboBox:hover {background:%(rowHover)s}
    QPushButton:checked, QToolButton:checked {background:%(selection)s;border:1px solid %(focus)s}
    QPushButton#primary {background:%(accent)s;color:%(onAccent)s;border:1px solid %(accent)s;font-weight:bold}
    QPushButton:focus,QToolButton:focus,QLineEdit:focus,QComboBox:focus {border:2px solid %(focus)s}
    QToolButton#tile {padding:8px;font-size:16px}
    QAbstractItemView {border:0;outline:none;selection-background-color:%(selection)s;selection-color:%(text)s}
    QAbstractItemView::item:selected {background:%(selection)s;color:%(text)s;border-radius:7px}
    QTreeView::item {height:32px;padding:0 4px}
    QAbstractItemView::item:hover:!selected {background:%(rowHover)s}
    QHeaderView::section {background:%(surface)s;color:%(textSub)s;border:none;padding:6px}
    QTabWidget::pane {border:0}
    QTabBar::tab {padding:8px 14px;color:%(textSub)s}
    QTabBar::tab:selected {color:%(text)s;border-bottom:2px solid %(focus)s}
    QSplitter::handle {background:%(line)s}
    """ % c + extra)


def label(text, name=''):
    w=W.QLabel(text)
    w.setObjectName(name)
    w.setTextFormat(Q.Qt.TextFormat.PlainText)
    return w


class Picker(W.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Kokage · 개인 설정')
        self.resize(754,590)
        state=preferences()
        self.family=state.get('theme','lumen')
        if self.family not in azure.COLLECTIONS:
            self.family='lumen'
        self.mode=state.get('variant','light')
        self.mode=self.mode if self.mode in ('light','dark') else 'light'
        outer=W.QVBoxLayout(self)
        outer.setContentsMargins(32,26,32,26)
        outer.setSpacing(18)
        header=W.QHBoxLayout()
        header.addWidget(label('개인 설정','title'))
        header.addStretch()
        self.modes={}
        for key,title in [('light','라이트'),('dark','다크')]:
            choice=W.QPushButton(title)
            choice.setCheckable(True)
            self.modes[key]=choice
            choice.clicked.connect(lambda _,m=key:self.change(mode=m))
            header.addWidget(choice)
        outer.addLayout(header)
        row=W.QHBoxLayout()
        row.setSpacing(20)
        self.cards={}
        for key in azure.COLLECTIONS:
            card=W.QToolButton()
            card.setObjectName('tile')
            card.setToolButtonStyle(Q.Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            card.setCheckable(True)
            card.setText(key.title())
            card.setIconSize(Q.QSize(300,188))
            card.setSizePolicy(W.QSizePolicy.Policy.Expanding,W.QSizePolicy.Policy.Fixed)
            card.clicked.connect(lambda _,f=key:self.change(family=f))
            row.addWidget(card)
            self.cards[key]=card
        outer.addLayout(row)
        self.wall=W.QComboBox()
        self.wall.setAccessibleName('배경화면')
        for k,t in [('auto','테마에 맞추기'),('keep','현재 배경 유지'),('lumen-light','실버'),
                    ('lumen-dark','미드나이트'),('shizuku-light','펄'),('shizuku-dark','사파이어')]:
            self.wall.addItem(t,k)
        policy=azure.wallpaper_plan(HOME,self.family,self.mode,None,False)[0]
        self.wall.setCurrentIndex(max(0,self.wall.findData(policy)))
        self.dock=W.QComboBox()
        self.dock.setAccessibleName('패널 구성')
        for k,t in [(None,'현재 구성 유지'),('on','상단 패널과 하단 독으로 분리'),('off','분리 전 패널로 복구')]:
            self.dock.addItem(t,k)
        for title,widget in [('배경화면',self.wall),('패널 구성',self.dock)]:
            line=W.QHBoxLayout()
            line.addWidget(label(title))
            line.addStretch()
            widget.setMinimumWidth(280)
            line.addWidget(widget)
            outer.addLayout(line)
        self.status=label('적용 전에는 현재 데스크톱을 유지합니다. 패널 변경은 다시 로그인하면 보입니다.','muted')
        self.status.setWordWrap(True)
        outer.addWidget(self.status)
        action=W.QHBoxLayout()
        restore=W.QPushButton('이전 설정 복구')
        restore.clicked.connect(self.restore)
        action.addWidget(restore)
        action.addStretch()
        self.apply_button=W.QPushButton('적용')
        self.apply_button.setObjectName('primary')
        self.apply_button.clicked.connect(self.apply)
        action.addWidget(self.apply_button)
        outer.addLayout(action)
        self.change()

    def change(self, family=None, mode=None):
        self.family=family or self.family
        self.mode=mode or self.mode
        style(self,self.family,self.mode)
        for key, button in self.modes.items():
            button.setChecked(key==self.mode)
        for key, card in self.cards.items():
            path=SHARE/f'backgrounds/kokage/{key}-{self.mode}.png'
            card.setChecked(key==self.family)
            card.setIcon(G.QIcon(str(path)))

    def apply(self):
        if not (SHARE/'kokage/kwin-session').is_file():
            W.QMessageBox.warning(self,'적용하지 않음','Kokage LXQt + KWin 세션 전용입니다.')
            return
        if W.QMessageBox.question(self,'개인 설정',f'{self.family.title()} · {self.mode} 테마를 현재 계정에 적용할까요?') != W.QMessageBox.StandardButton.Yes:
            return
        self.setEnabled(False)
        try:
            azure.apply(self.mode,HOME,backend='kwin',family=self.family,
                        wallpaper_policy=self.wall.currentData(),dock=self.dock.currentData(),preview=True)
            self.dock.setCurrentIndex(0)
            self.status.setText('설정을 저장했습니다. 열린 앱과 패널에 반영되지 않은 부분은 다시 로그인해 확인하세요.')
        except Exception as e:
            W.QMessageBox.warning(self,'설정을 확인하세요',str(e))
        finally:
            self.setEnabled(True)

    def restore(self):
        if W.QMessageBox.question(self,'복구','마지막 테마 적용 직전의 설정을 복구할까요?') != W.QMessageBox.StandardButton.Yes:
            return
        try:
            state=preferences()
            if not state.get('collections_preview'):
                raise RuntimeError('이 미리보기로 만든 백업만 복구할 수 있습니다.')
            azure.restore(HOME)
            state=preferences()
            self.change(state.get('theme') if state.get('theme') in azure.COLLECTIONS else 'lumen',
                        state.get('variant','light'))
            policy=azure.wallpaper_plan(HOME,self.family,self.mode,None,False)[0]
            self.wall.setCurrentIndex(max(0,self.wall.findData(policy)))
            self.dock.setCurrentIndex(0)
            self.status.setText('한 단계 복구했습니다. 원래 설정까지 복구한 후 다시 로그인하세요.' if state.get('collections_preview')
                                else '미리보기 전 설정을 복구했습니다. 다시 로그인해 주세요.')
        except Exception as e:
            W.QMessageBox.warning(self,'복구 보류',str(e))


if __name__=='__main__':
    if os.geteuid()==0:
        sys.exit('일반 사용자 계정에서 실행하세요.')
    app=W.QApplication(sys.argv)
    win=Picker()
    win.show()
    sys.exit(app.exec())
