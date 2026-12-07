"""Windows user-scoped storage and direct Ark requests for personal keys."""
import ctypes as ct
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, HTTPRedirectHandler, build_opener

STORE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "YierDeskPet"
if not getattr(sys, "frozen", False):
    STORE = STORE / "development"
DEFAULT_MODEL = "doubao-seed-2-0-mini-260428"


class Blob(ct.Structure):
    _fields_ = [('size',ct.c_uint32), ('data',ct.c_void_p)]


def protect(data, decrypt=False):
    buf = ct.create_string_buffer(data)
    src, dst = Blob(len(data), ct.addressof(buf)), Blob()
    crypt = ct.WinDLL('crypt32',use_last_error=True)
    call = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    if not call(ct.byref(src), None, None, None, None, 1, ct.byref(dst)):
        raise ct.WinError(ct.get_last_error())
    try:
        return ct.string_at(dst.data,dst.size)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(dst.data))


def save(value, name='personal'):
    path = STORE / (name+'.dpapi')
    if not value:
        path.unlink(missing_ok=True)
        return
    STORE.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=STORE,delete=False) as f:
        f.write(protect(value.encode('utf8')))
    try:
        os.replace(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def read(name='personal'):
    if name == 'package' and not getattr(sys,'frozen',False):
        return ''
    try:
        return protect((STORE/(name+'.dpapi')).read_bytes(),True).decode('utf8')
    except (OSError,UnicodeError):
        return ''


def automatic(invite):
    return not read() and bool(invite or read('package'))


def status(invite):
    if read():return '个人 Key 已启用 · 手动私聊直连火山方舟，按你的账号计费'
    if invite:return '已连接房主服务 · 可与一二和布布聊天'
    if read('package'):return '专用包已连接 · 可直接和一二、布布文字聊天'
    return '请先点右上角「API Key」配置火山方舟，离线互动无需配置。'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def direct(key, actor, history, memory):
    from ark_chat_service import make_messages, finish_reply, URL
    body = dict(model=read('model') or DEFAULT_MODEL,
                messages=make_messages(actor,history,memory=memory),
                thinking={'type':'disabled'},max_tokens=480)
    req = Request(URL,json.dumps(body).encode(),{'Content-Type':'application/json',
                                                'Authorization':'Bearer '+key})
    try:
        with build_opener(NoRedirect()).open(req,timeout=50) as response:
            line=json.load(response)['choices'][0]['message']['content'].strip()
            line=finish_reply(actor,history,line)
            if line:return line,''
    except HTTPError as exc:
        if exc.code==401:return '', 'bad_key'
        if exc.code in (402,429):return '', 'ark_limit'
        if exc.code in (400,403,404):return '', 'bad_model'
    except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError):
        return '', 'network'
    return '', 'ark_unavailable'


def configure(parent):
    from PyQt5.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QDialogButtonBox,QMessageBox
    dlg=QDialog(parent)
    dlg.setWindowTitle('火山方舟 · API Key')
    dlg.setMinimumWidth(420)
    box=QVBoxLayout(dlg)
    box.setContentsMargins(22,18,22,18)
    box.setSpacing(12)
    box.addWidget(QLabel('个人 API Key'))
    field=QLineEdit()
    field.setEchoMode(QLineEdit.Password)
    field.setPlaceholderText('已保存，留空沿用原密钥' if read() else '粘贴火山方舟 API Key')
    box.addWidget(field)
    box.addWidget(QLabel('模型 ID 或推理接入点 ID'))
    model=QLineEdit(read('model') or DEFAULT_MODEL)
    box.addWidget(model)
    info=QLabel('密钥由 Windows 加密保存在本机。手动发送的私聊和相关上下文直连火山方舟，可能产生费用。使用个人 Key 时暂停主动 AI 闲聊。建房和朗读需另行授权。')
    info.setWordWrap(True)
    info.setStyleSheet('color:#526174;')
    box.addWidget(info)
    buttons=QDialogButtonBox()
    remove=buttons.addButton('清除个人 Key',QDialogButtonBox.ResetRole)
    remove.setVisible(bool(read()))
    buttons.addButton('取消',QDialogButtonBox.RejectRole)
    buttons.addButton('保存',QDialogButtonBox.AcceptRole)
    box.addWidget(buttons)
    def apply(clear=False):
        try:
            if clear:
                save('')
                save('','model')
            else:
                key=field.text().strip() or read()
                value=model.text().strip() or DEFAULT_MODEL
                if not re.fullmatch(r'[!-~]{12,256}',key) or key.startswith('pet_'):
                    return QMessageBox.warning(dlg,'请检查密钥','请粘贴完整的火山方舟 API Key。')
                if not re.fullmatch(r'[A-Za-z0-9._-]{1,128}',value):
                    return QMessageBox.warning(dlg,'请检查模型','请输入模型 ID 或接入点 ID。')
                save(value,'model')
                save(key)
        except OSError:
            return QMessageBox.warning(dlg,'保存失败','无法写入 Windows 加密配置，请检查当前账户。')
        dlg.accept()
    buttons.accepted.connect(apply)
    buttons.rejected.connect(dlg.reject)
    remove.clicked.connect(lambda:apply(True))
    return dlg.exec_()==QDialog.Accepted
