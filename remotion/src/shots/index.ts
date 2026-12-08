import type React from 'react';
import type { ShotProps } from '../types';

/**
 * Sổ đăng ký cảnh: key = shot.id trong shotlist.json.
 * Mỗi cảnh thẻ shotcraft là một file src/shots/<shot.id>.tsx (chép từ demo TSX chính xác của thẻ rồi thay chữ).
 *   import { S01 } from './S01';
 *   export const SHOTS = { S01, ... };
 * Cảnh chưa đăng ký sẽ hiện Placeholder đỏ — render.mjs từ chối xuất bản giao khi còn Placeholder.
 */
export const SHOTS: Record<string, React.FC<ShotProps>> = {};
