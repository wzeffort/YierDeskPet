"""Opt-in version statistics. No access to chat, account or input data."""
import json
import threading
import uuid
from urllib.request import Request, urlopen


def payload(device, version, session):
    if device:
        return dict(device=device, version=version, session=session)


def attach(pet, version):
    from PyQt5.QtCore import QSettings, QTimer
    from PyQt5.QtWidgets import QMessageBox
    cfg = QSettings('YierDeskPet', 'Usage')
    session = uuid.uuid4().hex
    pending = threading.Lock()
    timer = QTimer(pet)
    timer.setInterval(120000)

    def send(item):
        try:
            req = Request('https://sportmaxshop.oilu.cn/deskpet-metrics/pulse',
                          json.dumps(item).encode(), {'Content-Type': 'application/json'})
            with urlopen(req, timeout=6):
                pass
        except Exception:
            pass
        finally:
            pending.release()

    def pulse():
        item = payload(cfg.value('anonymousId', ''), version, session)
        if item and pending.acquire(False):
            threading.Thread(target=send, args=(item,), daemon=True).start()

    def toggle(enabled):
        cfg.setValue('asked', True)
        if enabled:
            if not cfg.value('anonymousId', ''):
                cfg.setValue('anonymousId', uuid.uuid4().hex)
            timer.start()
            pulse()
        else:
            timer.stop()
            cfg.remove('anonymousId')
        cfg.sync()

    def ask():
        if not cfg.contains('asked'):
            box = QMessageBox(QMessageBox.Question, '一二桌宠 · 可选统计',
                '允许作者查看这台设备的版本和在线状态吗？\n\n同意后每两分钟发送随机设备号、启动编号和版本，用于统计安装、更新和活跃时间。不会发送姓名、输入内容或聊天记录。\n\n拒绝不影响使用。可随时在右键「设置」里关闭。',
                QMessageBox.Yes | QMessageBox.No, pet)
            box.setDefaultButton(QMessageBox.No)
            box.button(QMessageBox.Yes).setText('允许统计')
            box.button(QMessageBox.No).setText('不了，谢谢')
            box.finished.connect(lambda r: toggle(r == QMessageBox.Yes))
            pet.usage_prompt = box
            box.show()

    timer.timeout.connect(pulse)
    pet.set_usage = toggle
    pet.usage_enabled = lambda: bool(cfg.value('anonymousId', ''))
    if pet.usage_enabled():
        timer.start()
        pulse()
    else:
        QTimer.singleShot(1800, ask)
