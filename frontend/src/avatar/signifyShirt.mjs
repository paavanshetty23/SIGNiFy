import * as THREE from 'three';
import badgeUrl from '../imgs/penguin-on-dark.svg';

// The Signify T-shirt, painted over the avatar's own shirt texture so its seams and folds stay.
// The texture is a flat 1024 x 2048 pattern: front on the top half, back on the bottom half.
const PINE = '#0E4A40', CORAL = '#F0563B';
// Centre and width of the chest badge: the penguin in its lighter mint. Small and to one side: signs are made in front of the chest,
// and hands must stay easy to read.
const BADGE = { x: 602, y: 388, size: 150 };
const COLLARS = ['M384 184C396 232 430 279 512 279S628 232 642 184L612 170H412Z', 'M384 1210C410 1246 458 1255 512 1255S614 1246 642 1210L618 1190H406Z'];
const CUFFS = [[30, 256, 78, 258, 154, 470, 100, 470], [30, 1280, 78, 1282, 154, 1494, 100, 1494]];

export function wearSignifyShirt(material) {
  const original = material.map;
  if (!original?.image || material.userData.signifyShirt) return;
  const canvas = document.createElement('canvas');
  canvas.width = 1024; canvas.height = 2048;
  const context = canvas.getContext('2d');
  const paint = (badge) => {
    context.globalCompositeOperation = 'source-over';
    context.fillStyle = PINE;
    context.fillRect(0, 0, 1024, 2048);
    context.fillStyle = CORAL;
    for (const collar of COLLARS) context.fill(new Path2D(collar));
    for (const [ax, ay, bx, by, cx, cy, dx, dy] of CUFFS) {
      for (const side of [(x) => x, (x) => 1024 - x]) {
        context.beginPath();
        context.moveTo(side(ax), ay); context.lineTo(side(bx), by); context.lineTo(side(cx), cy); context.lineTo(side(dx), dy);
        context.fill();
      }
    }
    if (badge) context.drawImage(badge, BADGE.x - BADGE.size / 2, BADGE.y - BADGE.size * 0.45, BADGE.size, BADGE.size * 0.9);
    context.globalCompositeOperation = 'multiply';
    context.drawImage(original.image, 0, 0, 1024, 2048);
  };
  paint();

  const texture = new THREE.CanvasTexture(canvas);
  texture.flipY = original.flipY;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = original.wrapS; texture.wrapT = original.wrapT;
  texture.anisotropy = 8;
  material.map = texture;
  if ('shadeMultiplyTexture' in material) material.shadeMultiplyTexture = texture;
  material.color?.set('#ffffff');
  material.shadeColorFactor?.set('#8fa39d');
  material.userData.signifyShirt = true;
  material.needsUpdate = true;

  const badge = new Image();
  badge.onload = () => { paint(badge); texture.needsUpdate = true; };
  badge.src = badgeUrl;
}
