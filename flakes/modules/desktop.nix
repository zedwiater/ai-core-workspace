{ config, pkgs, lib, ... }:
{
  # The daily-os atom's system side: Omarchy's desktop shape as a block.
  services.displayManager.sddm = { enable = true; wayland.enable = true; };
  services.displayManager.autoLogin = { enable = true; user = "dezritawre"; };
  programs.hyprland.enable = true; # 0.56-class on the old host; nixpkgs carries its pin
  xdg.portal.enable = true;

  i18n.inputMethod = { enable = true; type = "fcitx5"; };

  environment.systemPackages = with pkgs; [
    chromium      # the desktop's browser tonight (omarchy-browser, Chromium 155)
    quickshell    # Omarchy's shell bar (0.3.2 tonight)
    alacritty
    ghostty
    hyprshot      # screenshot leg (screenshot atom carries grim/slurp/swappy too)
    wl-clipboard
    brightnessctl
    pamixer
    playerctl
    nautilus
  ];

  fonts.packages = with pkgs; [ nerd-fonts.jetbrains-mono noto-fonts ];
  services.gvfs.enable = true;
}
