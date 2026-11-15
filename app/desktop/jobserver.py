"""Windows Job Object supervision for the AgentSys backend sidecar.

Assigning the sidecar to a job with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE means
the OS terminates the backend if the desktop shell dies, so no orphaned
uvicorn/python process survives a crash.
"""

from __future__ import annotations

import ctypes
import logging
from ctypes import wintypes

JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JobObjectExtendedLimitInformation = 9


class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", wintypes.LARGE_INTEGER),
        ("PerJobUserTimeLimit", wintypes.LARGE_INTEGER),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class JobHandle:
    """Owns a single job object for the lifetime of the shell process."""

    def __init__(self) -> None:
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        self._kernel32.CreateJobObjectW.argtypes = [
            wintypes.LPVOID, wintypes.LPCWSTR]
        self._kernel32.SetInformationJobObject.restype = wintypes.BOOL
        self._kernel32.SetInformationJobObject.argtypes = [
            wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
        self._kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
        self._kernel32.AssignProcessToJobObject.argtypes = [
            wintypes.HANDLE, wintypes.HANDLE]
        self._kernel32.OpenProcess.restype = wintypes.HANDLE
        self._kernel32.OpenProcess.argtypes = [
            wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self._kernel32.CloseHandle.restype = wintypes.BOOL
        self._kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._handle: int | None = None

    def create(self) -> bool:
        if self._handle is not None:
            return True
        handle = self._kernel32.CreateJobObjectW(None, None)
        if not handle:
            logging.warning("CreateJobObject failed: %s", ctypes.get_last_error())
            return False
        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = self._kernel32.SetInformationJobObject(
            handle, JobObjectExtendedLimitInformation,
            ctypes.byref(info), ctypes.sizeof(info))
        if not ok:
            logging.warning("SetInformationJobObject failed: %s",
                            ctypes.get_last_error())
            self._kernel32.CloseHandle(handle)
            return False
        self._handle = handle
        return True

    def assign(self, pid: int) -> bool:
        if self._handle is None and not self.create():
            return False
        # AssignProcessToJobObject needs a process handle, not a PID.
        process = self._kernel32.OpenProcess(0x0100 | 0x0001, False, pid)
        if not process:
            logging.warning("OpenProcess failed: %s", ctypes.get_last_error())
            return False
        try:
            ok = self._kernel32.AssignProcessToJobObject(self._handle, process)
            if not ok:
                logging.warning("AssignProcessToJobObject failed: %s",
                                ctypes.get_last_error())
        finally:
            self._kernel32.CloseHandle(process)
        return bool(ok)

    def close(self) -> None:
        if self._handle is None:
            return
        self._kernel32.CloseHandle(self._handle)
        self._handle = None


JOB = JobHandle()


def assign_current_process_to_job(pid: int) -> bool:
    """Assign the sidecar process to the shell's job object."""
    return JOB.assign(pid)


def close_job() -> None:
    """Close the job handle; KILL_ON_JOB_CLOSE terminates any survivors."""
    JOB.close()