// Removing src from a loaded HTMLImageElement creates a broken-image user-agent
// shadow tree in Chromium (six DOM nodes per released image, retained across
// navigations). Give detached scene images a valid tiny transparent source
// instead: the large decoded source is released without a broken-image tree.
// This is an inline pixel, independent of network, CDN and the content cache.
const releasedPixel136 = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";
export function releaseImage136(image: HTMLImageElement) {
  if (image.src && image.src !== releasedPixel136) image.src = releasedPixel136;
}
