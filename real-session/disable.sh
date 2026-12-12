#!/usr/bin/env bash
# Undo enable.sh: the next login uses the system libgjs again.
rm -fv "$HOME"/.config/systemd/user/org.gnome.Shell@*.service.d/50-gjs-frame-gc.conf
rmdir "$HOME"/.config/systemd/user/org.gnome.Shell@*.service.d 2>/dev/null
systemctl --user daemon-reload
