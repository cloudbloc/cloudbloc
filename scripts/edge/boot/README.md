# Remote startup and storage check

Use only on the already paired account with a functioning Codex remote session. Run the following as that user from this directory. Lingering starts the user manager before interactive login and keeps it running after logout.

    install -Dm755 codex-remote-boot ~/.local/libexec/codex-remote-boot
    install -Dm644 codex-remote-boot.service ~/.config/systemd/user/codex-remote-boot.service
    sudo loginctl enable-linger "$USER"
    systemctl --user daemon-reload
    systemctl --user enable --now codex-remote-boot.service
    systemctl --user status codex-remote-boot.service

This one-shot starts an absent daemon at boot. It preserves an existing daemon and does not monitor reconnects, bypass authentication or resume a running conversation. Verify remote access after a supervised reboot. Disable future starts with systemctl --user disable codex-remote-boot.service. Restore the prior linger state if no other service needs it.
