/** Cắt phụ đề tiếng Việt: chọn khoảng trắng hợp nghĩa thay vì cắt ngay giữa từ ghép ("dữ / liệu"). Không phụ thuộc React. */
export type Cue = { text: string; start: number; end: number };

/** Từ thường mở đầu một cụm: xuống dòng NGAY TRƯỚC chúng thì tự nhiên. */
const OPEN = new Set(('và hoặc hay là thì mà nhưng nên vì do của cho để với từ đến tới vào trong ngoài trên dưới ở bằng qua theo về khi nếu như '
  + 'rồi còn cũng không chưa chẳng đừng đã đang sẽ được bị phải có chỉ rất các những một mỗi mọi bạn tôi mình nó họ chúng sau trước').split(' '));
/** Từ ghép hay gặp mà chữ sau trùng một từ ở OPEN, hoặc rất hay bị cắt đôi. */
const GLUE = new Set(('dữ liệu|system prompt|số điện|dẫn nguồn|agent con|câu hỏi|câu lệnh|trả lời|đơn giản|phức tạp|đơn hàng|khách hàng|hệ thống|tài liệu|chính sách|nội dung|nội bộ|công cụ|kiểm tra|thông tin|'
  + 'ví dụ|bắt đầu|kết quả|sử dụng|thư viện|mã nguồn|sản phẩm|phân loại|quản lý|số lượng|hình ảnh|điện thoại|máy tính|có thể|không thể|cho phép|để ý|'
  + 'bao giờ|bây giờ|tất cả|làm sao|thế nào|như thế|như vậy|vì vậy|cho nên|bởi vì|không phải|chưa được|không được|một số|sau đó|trước đó|trong đó|từ đó|'
  + 'đầu tiên|cuối cùng|thay vì|tự động|chắc chắn|hoàn toàn|quan trọng|cần thiết|bên trong|bên ngoài|bên trên|bên dưới|chúng ta|chúng tôi').split('|'));

const bare = (w: string) => w.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '');

/** Vị trí khoảng trắng tốt nhất để cắt đôi câu; mỗi nửa ≤ fit ký tự nếu có thể. -1 = không có chỗ cắt. */
export const breakAt = (text: string, fit = Infinity): number => {
  let best = -1;
  let cost = Infinity;
  for (let i = text.indexOf(' '); i > 0; i = text.indexOf(' ', i + 1)) {
    const a = text.slice(0, i);
    const b = text.slice(i + 1);
    const l = a.slice(a.lastIndexOf(' ') + 1);
    const r = b.split(' ', 1)[0];
    let c = Math.abs(a.length - b.length) / text.length;
    if (/[,;:.!?…]["”')]*$/.test(l)) c -= 0.5;
    else if (GLUE.has(`${bare(l)} ${bare(r)}`)) c += 0.8;
    else {
      if (OPEN.has(bare(r))) c -= 0.2;
      if (OPEN.has(bare(l))) c += 0.2; // đừng bỏ "của", "là"… lơ lửng cuối dòng
    }
    if (Math.max(a.length, b.length) > fit) c += 2;
    if (c < cost) { cost = c; best = i; }
  }
  return best;
};

/** Cắt câu dài thành các cụm ≤ max ký tự; giờ chia theo số ký tự. */
export const cues = (s: Cue, max: number): Cue[] => {
  if (s.text.length <= max) return [s];
  const i = breakAt(s.text);
  if (i < 0) return [s];
  const at = s.start + ((s.end - s.start) * i) / s.text.length;
  return [...cues({ text: s.text.slice(0, i), start: s.start, end: at }, max), ...cues({ text: s.text.slice(i + 1), start: at, end: s.end }, max)];
};

/** Chia một cụm thành 1–2 dòng, mỗi dòng khoảng ≤ fit ký tự. */
export const lines = (text: string, fit: number): string[] => {
  const i = text.length > fit ? breakAt(text, fit) : -1;
  return i < 0 ? [text] : [text.slice(0, i), text.slice(i + 1)];
};
