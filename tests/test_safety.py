from sysaide.core.safety import Risk, assess_app, is_protected_process


def test_protected_processes():
    assert is_protected_process("lsass.exe")
    assert is_protected_process("SVCHOST.EXE")
    assert not is_protected_process("spotify.exe")


def test_core_components_blocked():
    assert assess_app("Microsoft Visual C++ 2015-2022 Redistributable (x64)").risk == Risk.BLOCKED
    assert assess_app("Intel(R) Graphics Driver").risk == Risk.BLOCKED
    assert assess_app("Microsoft Edge WebView2 Runtime").risk == Risk.BLOCKED


def test_bloat_low_and_unknown_medium():
    assert assess_app("McAfee LiveSafe").risk == Risk.LOW
    assert assess_app("Some Random App").risk == Risk.MEDIUM


def test_vendor_high():
    assert assess_app("Dell Power Manager", "Dell Inc.").risk == Risk.HIGH


def test_dotnet_and_windows_desktop_runtime_are_blocked():
    for name in (
        "Microsoft Windows Desktop Runtime 10.0.9 (x64)",
        "Microsoft Windows Desktop Runtime - 8.0.23 (x64)",
        "Microsoft .NET Host - 8.0.5 (x64)",
        "Microsoft ASP.NET Core 8.0 Shared Framework",
    ):
        assert assess_app(name, "Microsoft Corporation").risk == Risk.BLOCKED, name
