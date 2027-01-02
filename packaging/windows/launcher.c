/* chess-trainer.exe: starts runtime\pythonw.exe trainer.py with the same arguments, no console. */
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, LPWSTR args, int show)
{
    static wchar_t dir[32768], command[65536];
    STARTUPINFOW startup = { .cb = sizeof startup };
    PROCESS_INFORMATION child;
    DWORD length = GetModuleFileNameW(NULL, dir, 32768);
    wchar_t *slash = wcsrchr(dir, L'\\');

    if (!length || length == 32768 || !slash)
        return 1;
    *slash = 0;
    if (_snwprintf(command, 65535, L"\"%ls\\runtime\\pythonw.exe\" \"%ls\\trainer.py\" %ls",
                   dir, dir, args) < 0)
        return 1;
    AllowSetForegroundWindow(ASFW_ANY);
    if (!CreateProcessW(NULL, command, NULL, NULL, FALSE, 0, NULL, NULL, &startup, &child)) {
        MessageBoxW(NULL, L"The runtime folder must stay next to chess-trainer.exe",
                    L"chess-trainer", MB_ICONERROR);
        return 1;
    }
    CloseHandle(child.hThread);
    CloseHandle(child.hProcess);
    return 0;
}
