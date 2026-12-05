"""Deterministic SVG verification tag and Code-39 barcode generator for basket tokens."""

import hashlib
import html

# Standard Code-39 bar-width encodings (1 = wide, 0 = narrow across 9 elements: B W B W B W B W B)
_CODE39 = {
    "0": "000110100", "1": "100100001", "2": "001100001", "3": "101100000",
    "4": "000110001", "5": "100110000", "6": "001110000", "7": "000100101",
    "8": "100100100", "9": "001100100", "A": "100001001", "B": "001001001",
    "C": "101001000", "D": "000011001", "E": "100011000", "F": "001011000",
    "G": "000001101", "H": "100001100", "I": "001001100", "J": "000011100",
    "K": "100000011", "L": "001000011", "M": "101000010", "N": "000010011",
    "O": "100010010", "P": "001010010", "Q": "000000111", "R": "100000110",
    "S": "001000110", "T": "000010110", "U": "110000001", "V": "011000001",
    "W": "111000000", "X": "010010001", "Y": "110010000", "Z": "011010000",
    "-": "010000101", ".": "110000100", " ": "011000100", "*": "010010100",
}


def render_qr_verification_svg(basket_id: str, qr_token: str, tamper_flag: int) -> str:
    """
    Renders a clean SVG identification tag combining a deterministic 2D matrix
    signature derived from qr_token and a standards-compliant Code-39 barcode.
    """
    digest = hashlib.sha256(qr_token.encode("utf-8")).digest()
    accent = "#ef4444" if tamper_flag else "#10b981"
    status_text = "TAMPER ALERT" if tamper_flag else "SEAL VERIFIED"

    # Build deterministic 11x11 visual matrix with corner finder squares
    cells = []
    size = 11
    cell_px = 10
    for r in range(size):
        for c in range(size):
            in_tl = r < 3 and c < 3
            in_tr = r < 3 and c >= size - 3
            in_bl = r >= size - 3 and c < 3
            if in_tl or in_tr or in_bl:
                filled = (r in (0, 2) or c in (0, 2) or (r == 1 and c == 1) or
                          (r == 1 and c == size - 2) or (r == size - 2 and c == 1))
            else:
                bit_idx = (r * size + c) % (len(digest) * 8)
                filled = bool((digest[bit_idx // 8] >> (bit_idx % 8)) & 1)
            if filled:
                cells.append(f'<rect x="{12 + c * cell_px}" y="{12 + r * cell_px}" width="9" height="9" rx="1.5" fill="#0f172a"/>')

    # Standards-compliant Code-39 barcode for qr_token
    clean_code = "".join(ch for ch in qr_token.upper() if ch in _CODE39 and ch != "*")
    encoded = f"*{clean_code}*"
    x_pos = 140
    bars = []
    for ch in encoded:
        pattern = _CODE39[ch]
        for idx, width_flag in enumerate(pattern):
            w = 3 if width_flag == "1" else 1
            if idx % 2 == 0:
                bars.append(f'<rect x="{x_pos}" y="52" width="{w}" height="42" fill="#0f172a"/>')
            x_pos += w
        x_pos += 2  # inter-character gap

    svg_width = max(360, x_pos + 18)
    safe_bid = html.escape(basket_id)
    safe_tok = html.escape(qr_token)
    return f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="134" viewBox="0 0 {svg_width} 134">
      <rect width="{svg_width}" height="134" rx="10" fill="#f8fafc" stroke="{accent}" stroke-width="2.5"/>
      {''.join(cells)}
      <text x="140" y="28" font-family="monospace" font-size="13" font-weight="bold" fill="#0f172a">BASKET: {safe_bid}</text>
      <text x="140" y="44" font-family="monospace" font-size="11" fill="#475569">TOKEN: {safe_tok}</text>
      {''.join(bars)}
      <rect x="140" y="102" width="120" height="20" rx="4" fill="{accent}"/>
      <text x="200" y="116" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="bold" fill="#ffffff">{status_text}</text>
    </svg>
    """
