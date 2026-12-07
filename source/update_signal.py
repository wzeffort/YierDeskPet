"""Local event used only to request a normal Qt shutdown after a verified update."""
import ctypes
import os
from ctypes import wintypes


def listen(app):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    create = kernel.CreateEventW
    create.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = create(None, False, False, 'Local\\YierDeskPet.Update.' + str(os.getpid()))
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    app.aboutToQuit.connect(lambda: kernel.CloseHandle(handle))

    def check():
        if kernel.WaitForSingleObject(handle, 0) == 0:
            app.quit()
    return check
