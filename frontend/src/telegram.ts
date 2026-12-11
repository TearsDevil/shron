type TelegramWebApp = {
  initData: string;
  platform: string;
  isVersionAtLeast(version: string): boolean;
  ready(): void;
  expand(): void;
  requestFullscreen(): void;
  setHeaderColor(color: string): void;
  setBackgroundColor(color: string): void;
  setBottomBarColor(color: string): void;
};

export function openTelegramFullscreen(): void {
  const webApp = (window as Window & { Telegram?: { WebApp?: TelegramWebApp } }).Telegram?.WebApp;
  if (!webApp?.initData) return;

  webApp.ready();
  webApp.expand();
  if (!webApp.isVersionAtLeast("8.0")) return;

  webApp.setHeaderColor("#120e0b");
  webApp.setBackgroundColor("#120e0b");
  webApp.setBottomBarColor("#17110d");
  if (webApp.platform !== "unknown") webApp.requestFullscreen();
}
