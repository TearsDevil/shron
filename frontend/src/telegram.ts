type TelegramWebApp = {
  initData: string;
  openTelegramLink?: (url:string) => void;
  platform: string;
  isVersionAtLeast(version: string): boolean;
  ready(): void;
  expand(): void;
  disableVerticalSwipes?(): void;
  isActive?: boolean;
  onEvent?(name: "activated" | "deactivated", cb: () => void): void;
  offEvent?(name: "activated" | "deactivated", cb: () => void): void;
  requestFullscreen(): void;
  setHeaderColor(color: string): void;
  setBackgroundColor(color: string): void;
  setBottomBarColor(color: string): void;
};

export function telegramWebApp(): TelegramWebApp | undefined {
  return (window as Window & { Telegram?: { WebApp?: TelegramWebApp } }).Telegram?.WebApp;
}

export function openTelegramFullscreen(): void {
  const webApp = telegramWebApp();
  if (!webApp?.initData) return;

  webApp.ready();
  webApp.expand();
  if (!webApp.isVersionAtLeast("8.0")) return;

  webApp.disableVerticalSwipes?.();
  webApp.setHeaderColor("#120e0b");
  webApp.setBackgroundColor("#120e0b");
  webApp.setBottomBarColor("#17110d");
  if (webApp.platform !== "unknown") try { webApp.requestFullscreen(); } catch { webApp.expand(); }
}
