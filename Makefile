PREFIX ?= /usr/local
DESTDIR ?=
APP = $(DESTDIR)$(PREFIX)

install:
	install -Dm644 trainer.py $(APP)/share/chess-trainer/trainer.py
	install -d $(APP)/bin
	printf '#!/bin/sh\nexec python3 $(PREFIX)/share/chess-trainer/trainer.py "$$@"\n' > $(APP)/bin/chess-trainer
	chmod 755 $(APP)/bin/chess-trainer
	install -Dm644 packaging/chess-trainer.desktop $(APP)/share/applications/chess-trainer.desktop
	install -Dm644 packaging/chess-trainer.png $(APP)/share/icons/hicolor/256x256/apps/chess-trainer.png
	install -Dm644 LICENSE $(APP)/share/licenses/chess-trainer/LICENSE

check:
	python3 test_trainer.py

.PHONY: install check
