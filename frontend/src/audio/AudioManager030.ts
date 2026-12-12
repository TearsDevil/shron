export type AudioChannel = "music" | "ambient" | "sfx";

export interface ChannelVolumes {
  music: number;
  ambient: number;
  sfx: number;
}

export class AudioManager030 {
  private volumes: ChannelVolumes = { music: 0.55, ambient: 0.65, sfx: 0.8 };
  private muted = false;
  private activeSfxKeys: string[] = [];

  setChannelVolume(channel: AudioChannel, value: number): void {
    this.volumes[channel] = Math.max(0, Math.min(1, value));
  }

  getVolumes(): ChannelVolumes {
    return { ...this.volumes };
  }

  setMuted(muted: boolean): void {
    this.muted = muted;
  }

  playSfx(cueKey: string): void {
    if (this.muted || this.volumes.sfx <= 0) return;
    this.activeSfxKeys.push(cueKey);
    if (this.activeSfxKeys.length > 32) {
      this.activeSfxKeys.shift();
    }
  }

  getRecentSfx(): string[] {
    return [...this.activeSfxKeys];
  }
}
