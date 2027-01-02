Name:           chess-trainer
Version:        1.1.0
Release:        1%{?dist}
Summary:        Window that shows the best Stockfish moves for the position you copied
License:        MIT
URL:            https://github.com/glime32/chess-trainer
Source0:        %{url}/releases/download/v%{version}/%{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  make
Requires:       python3
Requires:       stockfish
%if 0%{?suse_version}
Requires:       python3-PyQt6
%else
Requires:       python3-pyqt6
%endif
Requires:       python3-chess

%description
Copy a chess position (FEN or PGN): a small window shows the three best
Stockfish moves as arrows. Missed positions come back for review.

%prep
%autosetup

%build

%install
make install PREFIX=%{_prefix} DESTDIR=%{buildroot}

%files
%license %{_datadir}/licenses/chess-trainer/LICENSE
%doc README.md README.fr.md
%{_bindir}/chess-trainer
%{_datadir}/chess-trainer/
%{_datadir}/applications/chess-trainer.desktop
%{_datadir}/icons/hicolor/256x256/apps/chess-trainer.png

%changelog
* Sat Jan 02 2027 glime32 <205535516+glime32@users.noreply.github.com> - 1.1.0-1
- First package
