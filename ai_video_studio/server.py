import base64
import hashlib
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Ensure local imports resolve cleanly regardless of cwd
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import renderer

STATIC_DIR = os.path.join(BASE_DIR, "static")
CACHE_DIR = os.path.join(renderer.OUTPUT_DIR, "media_cache")
UPLOAD_DIR = os.path.join(renderer.OUTPUT_DIR, "uploads")
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

USER_AGENT = "NhungDieuBiAnVideoStudio/1.0 (https://www.youtube.com/@NhungDieuBiAnAI; local creator tool)"
JOBS = {}  # job_id -> {status, message, percent, result, error}


# =====================================================================
# 1. BUILT-IN VIRAL PRESETS (Works immediately even without API key!)
# =====================================================================
PRESET_SCRIPTS = {
    "vo_tac_thien_the_vang_vn": {
        "mode": "history_vn",
        "aspect": "9:16",
        "voice": "vi-VN-NamMinhNeural",
        "speed_pct": 12,
        "slug": "Vo_Tac_Thien_The_Vang_Short",
        "title": "Thẻ vàng trên đỉnh Tung Sơn: Võ Tắc Thiên đã lén xin tha tội lỗi gì ở tuổi 77? #Shorts",
        "description": (
            "Năm 1982, một người hái thuốc trên đỉnh núi Tung Sơn (Hà Nam) bất ngờ nhặt được tấm thẻ vàng ròng tinh khiết 96% "
            "nhét sâu trong khe đá — di vật trên mặt đất duy nhất gắn liền với lễ nghi cá nhân của Võ Tắc Thiên, nay là bảo vật của Bảo tàng Hà Nam.\n\n"
            "63 chữ Hán khắc trên vàng ghi rõ năm 700, ở tuổi 77, nữ hoàng đế sắt máu từng tự chế chữ 'Chiếu' (nhật nguyệt giữa trời) "
            "lại lén sai đạo sĩ Hồ Siêu lên đỉnh núi thiêng cầu xin thần linh xóa bỏ tội lỗi cho mình. "
            "Theo bạn, bà day dứt vì máu mủ đã đổ trên đường đoạt ngôi, hay chỉ làm nghi lễ Đạo giáo cầu trường thọ sau cơn bạo bệnh? Bình luận ngay nhé!\n\n"
            "#VoTacThien #BiAnLichSu #KhaoCo #CoVatTrungHoa #LichSuTrungQuoc #Shorts"
        ),
        "tags": (
            "võ tắc thiên, thẻ vàng võ tắc thiên, trừ tội kim giản, bí ẩn võ tắc thiên, nữ hoàng đế trung hoa, "
            "bảo tàng hà nam, núi tung sơn, lịch sử trung quốc, khảo cổ học, những điều bí ẩn, giải mã lịch sử"
        ),
        "scenes": [
            {
                "hook": "THẺ VÀNG XIN THA TỘI CỦA VÕ TẮC THIÊN?",
                "narration": "Năm 1982, một người hái thuốc trên đỉnh Tung Sơn bất ngờ nhặt được tấm thẻ vàng ròng nhét sâu trong khe đá: di vật trên mặt đất duy nhất của Võ Tắc Thiên.",
                "wiki_query": "Chinese gold slip for absolving sin",
            },
            {
                "hook": "",
                "narration": "Lá vàng tinh khiết chín mươi sáu phần trăm khắc sáu mươi ba chữ Hán, ghi rõ năm bảy trăm, bà sai đạo sĩ lên đỉnh núi thiêng cầu thần linh xóa bỏ tội lỗi cho mình.",
                "wiki_query": "Song Shan 01 (Song Mountain)",
            },
            {
                "hook": "",
                "narration": "Điều gây chấn động là suốt đời cầm quyền, nữ hoàng đế duy nhất Trung Hoa nổi tiếng sắt máu, dám thanh trừng cả hoàng tộc họ Lý mà chưa từng cúi đầu trước ai.",
                "wiki_query": "唐后行從圖 (局部) - 武則天",
            },
            {
                "hook": "",
                "narration": "Ngay trên lá vàng vẫn khắc chữ Chiếu do bà tự chế, nghĩa là nhật nguyệt giữa trời, nhưng người tự ví mình ngang trăng sao ấy lại lén xin tha tội ở tuổi bảy mươi bảy.",
                "wiki_query": "20210220 Wu Zetian Gold Strip, Henan Museum",
            },
            {
                "hook": "",
                "narration": "Giới sử học vẫn tranh luận: bà day dứt vì máu mủ đã đổ trên đường đoạt ngôi, hay chỉ làm lễ Đạo giáo cầu sống thêm sau cơn bạo bệnh? Theo bạn là lý do nào?",
                "wiki_query": "Gilded Statue of Wu Zetian in Huangze Temple",
            },
        ],
    },
    "kiem_cau_tien_vn": {
        "mode": "history_vn",
        "aspect": "9:16",
        "voice": "vi-VN-NamMinhNeural",
        "speed_pct": 12,
        "slug": "Kiem_Viet_Vuong_Cau_Tien_Short",
        "title": "Kiếm Việt Vương Câu Tiễn: Vì sao chôn 2.500 năm dưới bùn vẫn sắc bén không gỉ? #Shorts",
        "description": (
            "Năm 1965 tại Giang Lăng (Hồ Bắc), các nhà khảo cổ khai quật mộ cổ Vọng Sơn số 1 ngập nước ngầm và rút ra một thanh kiếm đồng "
            "khiến cả thế giới sửng sốt: sau hơn 2.400 năm, lưỡi kiếm vẫn sáng loáng không một vết gỉ và chém ngọt đứt đôi chồng hơn 20 tờ giấy!\n\n"
            "8 chữ cổ 'Điểu trùng thư' xác nhận đây là báu vật của Việt Vương Câu Tiễn. Phân tích từ Đại học Phúc Đán phát hiện kỹ thuật đúc hai hợp kim "
            "(sống kiếm nhiều đồng dẻo dai, lưỡi nhiều thiếc siêu cứng) cùng lớp lưu huỳnh chống ăn mòn. "
            "Theo bạn, đó là bí thuật luyện kim đã thất truyền của nước Việt hay nhờ chiếc vỏ gỗ sơn mài kín khí dưới bùn sâu? Bình luận ngay nhé!\n\n"
            "#VietVuongCauTien #BiAnLichSu #KhaoCo #CoVatTrungHoa #LichSuTrungQuoc #Shorts"
        ),
        "tags": (
            "kiếm việt vương câu tiễn, việt vương câu tiễn, thanh kiếm 2500 năm không gỉ, bảo tàng hồ bắc, "
            "cổ vật trung quốc, bí ẩn lịch sử trung quốc, khảo cổ học, nếm mật nằm gai, những điều bí ẩn, giải mã cổ đại"
        ),
        "scenes": [
            {
                "hook": "CHÔN 2.500 NĂM VẪN KHÔNG GỈ?",
                "narration": "Năm 1965 tại Hồ Bắc, các nhà khảo cổ rút một thanh kiếm đồng ra khỏi ngôi mộ ngập nước bùn suốt hai nghìn bốn trăm năm và chết lặng.",
                "wiki_query": "Sword of Goujian",
            },
            {
                "hook": "",
                "narration": "Lưỡi kiếm không một vết gỉ sét, vẫn sáng loáng và sắc bén tới mức làm đứt tay nhà khảo cổ, rồi chém ngọt đứt đôi chồng hơn hai mươi tờ giấy.",
                "wiki_query": "Sword of Goujian Hubei Provincial Museum 03",
            },
            {
                "hook": "",
                "narration": "Ngay dưới chuôi nạm ngọc lam là tám chữ vàng cổ xác nhận chủ nhân: Việt Vương Câu Tiễn, vị vua nổi tiếng với điển tích nếm mật nằm gai.",
                "wiki_query": "Sword of Goujian Hubei Provincial Museum 08",
            },
            {
                "hook": "",
                "narration": "Phân tích từ Đại học Phúc Đán cho thấy sống kiếm nhiều đồng để dẻo dai, rìa lưỡi nhiều thiếc để siêu cứng, kèm một lớp hợp chất lưu huỳnh chống ăn mòn kỳ lạ.",
                "wiki_query": "Sword of Goujian Hubei Provincial Museum 10",
            },
            {
                "hook": "",
                "narration": "Theo bạn, lớp chống gỉ đó là bí thuật luyện kim đã thất truyền của nước Việt, hay chỉ nhờ chiếc vỏ gỗ sơn mài kín khí dưới bùn sâu? Bình luận ngay nhé!",
                "wiki_query": "Sword of Goujian Hubei Provincial Museum 02",
            },
        ],
    },
    "tao_thao_72_mo_vn": {
        "mode": "history_vn",
        "aspect": "9:16",
        "voice": "vi-VN-NamMinhNeural",
        "speed_pct": 10,
        "slug": "Tao_Thao_72_Mo_Gia_Short",
        "title": "72 ngôi mộ giả của Tào Tháo: Ngôi mộ thật năm 2009 đã giải đáp được gì? #Shorts",
        "description": (
            "Truyền thuyết Tam Quốc kể rằng Tào Tháo cho lập tới 72 ngôi mộ giả để không kẻ trộm mộ nào tìm được thi hài. "
            "Thế nhưng cuối năm 2009, các nhà khảo cổ đã khai quật một lăng mộ Đông Hán lớn tại Tây Cao Huyệt (An Dương, Hà Nam), "
            "tìm thấy hài cốt người đàn ông khoảng 60 tuổi cùng thẻ đá khắc chữ 'Ngụy Vũ Vương'.\n\n"
            "Dù xét nghiệm ADN của Đại học Phúc Đán ủng hộ giả thuyết đây là Cao Lăng thật, nhiều học giả vẫn tranh cãi vì ngôi mộ thiếu ấn tín chính thức. "
            "Theo bạn, ngôi mộ ở An Dương thực sự là Tào Tháo hay bí ẩn 72 ngôi mộ giả vẫn chưa bị hóa giải? Bình luận ngay nhé!\n\n"
            "#TaoThao #TamQuoc #BiAnLichSu #KhaoCo #LichSuTrungQuoc #Shorts"
        ),
        "tags": (
            "tào tháo, 72 ngôi mộ giả của tào tháo, mộ tào tháo, lăng mộ tào tháo an dương, cao lăng tào tháo, "
            "tam quốc, bí ẩn tam quốc, bí ẩn lịch sử trung quốc, khảo cổ học, những điều bí ẩn, giải mã lịch sử"
        ),
        "scenes": [
            {
                "hook": "72 NGÔI MỘ GIẢ CỦA TÀO THÁO?",
                "narration": "Truyền thuyết kể rằng khi Tào Tháo qua đời năm 220, bảy mươi hai cỗ quan tài đã cùng lúc ra khỏi thành để đánh lừa kẻ trộm mộ.",
                "wiki_query": "Statue of Cao Cao",
            },
            {
                "hook": "",
                "narration": "Suốt gần mười tám thế kỷ, không ai biết nắm xương thật của vị gian hùng Tam Quốc nằm ở đâu, dù chính sử ghi ông dặn chôn cất cực kỳ giản dị.",
                "wiki_query": "Cao Cao scth",
            },
            {
                "hook": "",
                "narration": "Mãi đến cuối năm 2009, giới khảo cổ chấn động khi khai quật ngôi mộ lớn ở An Dương, Hà Nam, tìm thấy hộp sọ đàn ông khoảng sáu mươi tuổi.",
                "wiki_query": "20250913 Gao Mausoleum of Cao Cao 05",
            },
            {
                "hook": "",
                "narration": "Cạnh đó là thẻ đá khắc chữ Ngụy Vũ Vương và xét nghiệm ADN từ Đại học Phúc Đán khớp với hậu duệ họ Tào, nhưng nhiều học giả vẫn nghi ngờ vì mộ thiếu ấn tín.",
                "wiki_query": "20250913 Gao Mausoleum of Cao Cao 02",
            },
            {
                "hook": "",
                "narration": "Theo bạn, ngôi mộ ở An Dương thực sự là Tào Tháo, hay bảy mươi hai ngôi mộ giả vẫn chưa bị hóa giải? Bình luận ngay nhé!",
                "wiki_query": "20250913 Gao Mausoleum of Cao Cao 01",
            },
        ],
    },
    "ho_citadel_vn": {
        "mode": "history_vn",
        "aspect": "9:16",
        "voice": "vi-VN-NamMinhNeural",
        "speed_pct": 8,
        "slug": "Bi_An_Thanh_Nha_Ho",
        "title": "Thành Nhà Hồ: Người xưa ghép đá 20 tấn không xi măng thế nào? #Shorts",
        "description": (
            "Hơn 600 năm trôi qua, những khối đá xanh nặng tới 20 tấn của Thành Nhà Hồ (Thanh Hóa) vẫn khít đến mức "
            "lưỡi dao mỏng cũng khó lách qua — dù hoàn toàn không dùng một giọt vữa hay xi măng nào.\n\n"
            "Chỉ trong 3 tháng năm 1397, Hồ Quý Ly đã huy động sức người vận chuyển hàng vạn khối đá khổng lồ bằng cách nào? "
            "Theo bạn, bí quyết nằm ở (1) con lăn đá và đường trượt đất sét, hay (2) bè mảng theo dòng sông Mã mùa nước nổi? "
            "Để lại bình luận bên dưới nhé!\n\n"
            "#ThanhNhaHo #LichSuVietNam #BiAnLichSu #KhaoCo #DiSanTheGioi #Shorts"
        ),
        "tags": (
            "thành nhà hồ, bí ẩn thành nhà hồ, hồ quý ly, lịch sử việt nam, bí ẩn lịch sử, "
            "khảo cổ học, thành đá thanh hóa, kiến trúc cổ đại, những điều bí ẩn, giải mã lịch sử"
        ),
        "scenes": [
            {
                "hook": "GHÉP ĐÁ 20 TẤN KHÔNG XI MĂNG?",
                "narration": "Hơn sáu trăm năm trôi qua, tòa thành đá khổng lồ này ở Việt Nam vẫn đứng vững mà không cần một giọt xi măng nào.",
                "wiki_query": "Citadel of the Ho Dynasty stone gate",
            },
            {
                "hook": "",
                "narration": "Đó là Thành Nhà Hồ ở Thanh Hóa, được Hồ Quý Ly cho xây dựng thần tốc chỉ trong vỏn vẹn ba tháng vào năm 1397.",
                "wiki_query": "Ho Dynasty Citadel Thanh Hoa Vietnam",
            },
            {
                "hook": "",
                "narration": "Nhiều phiến đá nặng từ mười lăm đến hai mươi tấn, nhưng được mài phẳng và xếp khít tới mức lưỡi dao mỏng cũng khó lách qua.",
                "wiki_query": "Inca stone wall dry masonry blocks",
            },
            {
                "hook": "",
                "narration": "Các nhà khảo cổ phát hiện dấu tích con lăn đá bi ở mỏ An Tôn, nhưng cách nâng phiến đá hai mươi tấn lên cao vẫn gây tranh cãi.",
                "wiki_query": "Ancient quarry stone blocks archaeology",
            },
            {
                "hook": "",
                "narration": "Theo bạn, người xưa kéo đá bằng đường trượt đất sét hay chở bè mùa nước nổi? Hãy bình luận ý kiến của bạn nhé!",
                "wiki_query": "Citadel of the Ho Dynasty south gate",
            },
        ],
    },
    "tu_dai_khi_vn": {
        "mode": "history_vn",
        "aspect": "9:16",
        "voice": "vi-VN-NamMinhNeural",
        "speed_pct": 8,
        "slug": "Tu_Dai_Khi_An_Nam_Bien_Mat",
        "title": "An Nam Tứ Đại Khí: 4 bảo vật đồng khổng lồ biến mất đi đâu? #Shorts",
        "description": (
            "Tháp Báo Thiên cao hàng chục mét, Chuông Quy Điền nặng hàng tấn, Vạc Phổ Minh và Tượng Phật Quỳnh Lâm — "
            "bốn kiệt tác đúc đồng từng khiến cả phương Bắc kinh ngạc giờ không còn lại dấu vết.\n\n"
            "Sử cũ ghi quân Minh đã phá hủy để đúc vũ khí, nhưng liệu có bảo vật nào vẫn còn nằm sâu dưới lòng bùn sông Hồng? "
            "Theo bạn, Chuông Quy Điền đã bị nấu chảy hoàn toàn hay vẫn còn vùi lấp đâu đó tại Hà Nội?\n\n"
            "#AnNamTuDaiKhi #LichSuVietNam #BiAnLichSu #NhaLy #NhaTran #KhaoCo #Shorts"
        ),
        "tags": (
            "an nam tứ đại khí, chuông quy điền, tháp báo thiên, vạc phổ minh, lịch sử việt nam, "
            "bí ẩn lịch sử việt nam, khảo cổ học, thời lý trần, những điều bí ẩn, cổ vật việt nam"
        ),
        "scenes": [
            {
                "hook": "4 BẢO VẬT VIỆT NAM BIẾN MẤT?",
                "narration": "Đại Việt từng sở hữu bốn bảo vật bằng đồng khổng lồ tới mức sứ thần phương Bắc nhìn thấy cũng phải kinh ngạc.",
                "wiki_query": "Vietnamese bronze bell temple",
            },
            {
                "hook": "",
                "narration": "Sử sách gọi đó là An Nam Tứ Đại Khí, gồm Tháp Báo Thiên, Chuông Quy Điền, Vạc Phổ Minh và Tượng Phật chùa Quỳnh Lâm.",
                "wiki_query": "Pho Minh Temple Nam Dinh tower",
            },
            {
                "hook": "",
                "narration": "Riêng quả chuông Quy Điền thời Lý nặng hàng vạn cân, tương truyền đánh lên vang xa cả một vùng kinh thành Thăng Long.",
                "wiki_query": "Ancient Asian bronze bell",
            },
            {
                "hook": "",
                "narration": "Thế nhưng đầu thế kỷ mười lăm, quân Minh xâm lược đã cho phá hủy các bảo vật này để lấy đồng đúc súng đạn.",
                "wiki_query": "Ancient Chinese bronze cannon Ming dynasty",
            },
            {
                "hook": "",
                "narration": "Theo bạn, cả bốn bảo vật đã bị nấu chảy hết, hay vẫn còn mảnh tích nằm sâu dưới lòng đất Hà Nội? Bình luận ngay nhé!",
                "wiki_query": "Thang Long Imperial Citadel archaeology",
            },
        ],
    },
    "flores_food_doodle_en": {
        "mode": "doodle_2d",
        "aspect": "9:16",
        "voice": "en-US-AndrewNeural",
        "speed_pct": 5,
        "slug": "What_Did_Flores_Hobbits_Eat",
        "title": "What Did the 3.5-Foot Hobbits of Flores Actually Hunt? #shorts",
        "description": (
            "On the isolated island of Flores, evolution flipped size upside down. While ancient humans (Homo floresiensis) "
            "shrank to just 3.5 feet tall, the island's rats grew giant—and 6-foot-tall killer storks walked the ground.\n\n"
            "Cave bones from Liang Bua show these tiny humans hunted dwarf Stegodon elephants alongside Komodo dragons. "
            "Would you survive one week on prehistoric Flores? Tell us in the comments!\n\n"
            "#shorts #homofloresiensis #humanevolution #prehistory #ancienthumans #unsolvedmysteries #doodleanimation"
        ),
        "tags": (
            "Homo floresiensis, hobbits of Flores, Liang Bua cave, Stegodon, giant stork Leptoptilos robustus, "
            "ancient humans, human evolution, prehistory, archaeology, hand drawn doodle animation, youtube shorts"
        ),
        "scenes": [
            {
                "hook": "TINY HUMANS. GIANT MONSTERS.",
                "narration": "You are three and a half feet tall, and the birds on your island are bigger than you.",
                "doodle_preset": "mystery_night",
            },
            {
                "hook": "LIANG BUA CAVE BONES",
                "narration": "Inside Liang Bua Cave on Flores, archaeologists found animal bones right beside tiny stone blades.",
                "doodle_preset": "cave_discovery",
            },
            {
                "hook": "DWARF ELEPHANTS & GIANT RATS",
                "narration": "The hobbits hunted thousand-pound dwarf elephants, giant rats, and shared the island with Komodo dragons.",
                "doodle_preset": "ancient_savanna",
            },
            {
                "hook": "6-FOOT CARNIVORE STORKS!",
                "narration": "Even stranger, a six-foot-tall meat-eating stork roamed Flores—big enough to hunt a hobbit child.",
                "doodle_preset": "science_compare",
            },
            {
                "hook": "WOULD YOU SURVIVE FLORES?",
                "narration": "Yet these tiny humans survived there for tens of thousands of years. Would you last one week on Flores? Comment below.",
                "doodle_preset": "mystery_night",
            },
        ],
    },
}


# =====================================================================
# 2. WIKIMEDIA COMMONS & WIKIPEDIA REAL ARCHIVAL PHOTO FETCHER
# =====================================================================
def _http_get_json(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_cached(img_url):
    ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    h = hashlib.md5(img_url.encode("utf-8")).hexdigest()[:16]
    local_path = os.path.join(CACHE_DIR, f"wiki_{h}{ext}")
    if os.path.exists(local_path) and os.path.getsize(local_path) > 4000:
        return local_path
    req = urllib.request.Request(img_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=14) as resp:
        data = resp.read()
    if len(data) < 4000:
        return None
    with open(local_path, "wb") as f:
        f.write(data)
    return local_path


def search_wikimedia_images(query, limit=4):
    query = (query or "").strip()
    if not query:
        return []
    candidates = []

    # 1) Search Wikimedia Commons File namespace (6)
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": "6",
        "gsrlimit": "12",
        "prop": "imageinfo",
        "iiprop": "url|mime|size",
        "iiurlwidth": "1280",
    })
    try:
        data = _http_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
        pages = (data.get("query") or {}).get("pages") or {}
        for pg in sorted(pages.values(), key=lambda x: x.get("index", 999)):
            ii = (pg.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            w_px = ii.get("width", 0)
            h_px = ii.get("height", 0)
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            if w_px < 450 or h_px < 450:
                continue
            thumb_url = ii.get("thumburl") or ii.get("url")
            if thumb_url:
                title_clean = re.sub(r"^File:", "", pg.get("title", "")).rsplit(".", 1)[0][:60]
                candidates.append((thumb_url, title_clean))
    except Exception:
        pass

    # 2) Fallback: Wikipedia article pageimages (en first, vi only if query has non-ASCII Vietnamese)
    if len(candidates) < limit:
        langs = ("vi", "en") if any(ord(ch) > 127 for ch in query) else ("en",)
        for lang in langs:
            p2 = urllib.parse.urlencode({
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": "6",
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": "1280",
            })
            try:
                d2 = _http_get_json(f"https://{lang}.wikipedia.org/w/api.php?{p2}")
                p2_pages = (d2.get("query") or {}).get("pages") or {}
                for pg in sorted(p2_pages.values(), key=lambda x: x.get("index", 999)):
                    src = (pg.get("thumbnail") or {}).get("source")
                    if src and not src.lower().endswith((".svg", ".svg.png", ".gif")):
                        candidates.append((src, pg.get("title", query)))
            except Exception:
                pass

    results = []
    seen = set()
    for url, title in candidates:
        if url in seen:
            continue
        seen.add(url)
        try:
            local = _download_cached(url)
            if local:
                results.append({
                    "title": title,
                    "local_path": local,
                    "preview_url": "/api/media?path=" + urllib.parse.quote(local),
                })
                if len(results) >= limit:
                    break
        except Exception:
            continue
    return results


# =====================================================================
# 3. GEMINI AI SCRIPT + METADATA GENERATOR
# =====================================================================
def generate_script_with_gemini(api_key, topic, mode, auto_images=True):
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("Vui lòng dán Gemini API Key (lấy miễn phí tại aistudio.google.com) hoặc chọn Mẫu kịch bản có sẵn.")

    if mode == "history_vn":
        sys_prompt = f"""Bạn là biên kịch YouTube Shorts hàng đầu cho kênh '@NhungDieuBiAnAI' (ngách Bí ẩn Lịch sử & Khảo cổ học có thật, tệp khán giả chính Nam 30-45 tuổi).
Hãy viết kịch bản Short dài 26-34 giây (chia đúng 5 cảnh, tổng lời đọc 95-120 từ tiếng Việt) về chủ đề: "{topic}".

QUY TẮC BẮT BUỘC ĐỂ ĐẠT >75% STAYED TO WATCH & >100% APV:
1. Cảnh 1 'hook': Câu hỏi nghịch lý cực gắt IN HOA tối đa 6-8 chữ (ví dụ: "VÌ SAO LĂNG VẪN CHƯA ĐƯỢC MỞ?"). Cảnh 2-5 để 'hook' là chuỗi rỗng "".
2. Lời đọc ('narration'): Nhịp nhanh, sắc bén, nêu tên nhà nghiên cứu / địa danh / niên đại có thật, tách bạch rõ dữ kiện khảo cổ đã xác thực và giả thuyết còn tranh cãi.
3. Cảnh 5 'narration' BẮT BUỘC kết bằng 1 câu hỏi tranh luận chia 2 phe rõ rệt để người xem bình luận ("Theo bạn, đó là do A hay B? Bình luận ngay nhé!").
4. Trong 'title' và 'description', mọi con số PHẢI viết bằng chữ số chuẩn (ví dụ: 2.300 năm, 37 người), TUYỆT ĐỐI không viết số bằng chữ kiểu TTS và không gắn tag #PhimNganAI.
5. 'tags': Chuỗi từ khóa SEO cách nhau dấu phẩy, tổng độ dài DƯỚI 460 ký tự.
6. Mỗi cảnh phải có 'wiki_query' bằng TIẾNG ANH cụ thể để tìm ảnh chụp hiện vật/di tích/bảo tàng thật trên Wikimedia Commons (ví dụ: "Dong Son bronze drum", "Terracotta Army Xi'an").

Trả về đúng JSON hợp lệ theo cấu trúc:
{{
  "slug": "Ten_File_Khong_Dau",
  "title": "Tiêu đề dưới 75 ký tự có câu hỏi gây tò mò #Shorts",
  "description": "Đoạn mô tả 3-4 câu + câu hỏi thảo luận + dòng hashtags (#BiAnLichSu #KhaoCo ... #Shorts)",
  "tags": "từ khóa 1, từ khóa 2, ...",
  "scenes": [
    {{"hook": "6-8 CHỮ IN HOA", "narration": "...", "wiki_query": "English museum/site query"}},
    {{"hook": "", "narration": "...", "wiki_query": "..."}}
  ]
}}"""
    else:
        sys_prompt = f"""You are the viral scriptwriter for '@AncientUnknownsDoodle' (2D hand-drawn doodle YouTube Shorts about unsolved mysteries of ancient humans, archaeology, and evolution).
Write a 28-36 second Short (5 scenes, 90-115 spoken English words total, calm intelligent 2nd-person voice) on topic: "{topic}".
Rules:
1. Scene 1 starts inside a striking sensory hook or paradox. Each scene has a short 'hook' headline (3-5 uppercase words) and 'doodle_preset' chosen strictly from: ["mystery_night", "cave_discovery", "ancient_savanna", "ghost_dna", "science_compare", "outdoor_map"].
2. Include real researchers/sites, separate established science from hypotheses, and end Scene 5 with a polarizing comment question ("Do you think...? Comment below.").
3. 'tags' comma-separated string MUST be under 460 characters.
Return valid JSON with keys: slug, title, description, tags, scenes (array of {{hook, narration, doodle_preset}})."""

    payload = json.dumps({
        "contents": [{"parts": [{"text": sys_prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json",
        },
    }).encode("utf-8")

    last_err = None
    raw_text = None
    for model_name in ("gemini-2.5-flash", "gemini-2.0-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={urllib.parse.quote(api_key)}"
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
            break
        except Exception as e:
            last_err = e

    if not raw_text:
        raise RuntimeError(f"Không gọi được Gemini API: {last_err}")

    clean_json = re.sub(r"^```json\s*|\s*```$", "", raw_text.strip())
    result = json.loads(clean_json)

    # Enforce < 485 chars on YouTube Tags
    tags = (result.get("tags") or "").strip()
    if len(tags) > 485:
        parts = [p.strip() for p in tags.split(",") if p.strip()]
        kept = []
        for p in parts:
            cand = ", ".join(kept + [p])
            if len(cand) <= 480:
                kept.append(p)
            else:
                break
        result["tags"] = ", ".join(kept)

    # Auto-fetch real archival Wikimedia images for history_vn scenes
    if auto_images and mode == "history_vn":
        for sc in result.get("scenes", []):
            q = sc.get("wiki_query") or topic
            imgs = search_wikimedia_images(q, limit=1)
            if imgs:
                sc["image_path"] = imgs[0]["local_path"]
                sc["preview_url"] = imgs[0]["preview_url"]

    return result


# =====================================================================
# 4. HTTP SERVER HANDLERS
# =====================================================================
class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return  # Keep console clean

    def _send_json(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(body.decode("utf-8"))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if route == "/api/presets":
            return self._send_json({"ok": True, "presets": PRESET_SCRIPTS})

        if route == "/api/job_status":
            jid = (qs.get("id") or [""])[0]
            job = JOBS.get(jid)
            if not job:
                return self._send_json({"ok": False, "error": "Không tìm thấy tiến trình"}, 404)
            return self._send_json({"ok": True, **job})

        if route == "/api/media":
            fpath = (qs.get("path") or [""])[0]
            if not fpath or not os.path.isfile(fpath):
                self.send_error(404, "File not found")
                return
            ctype = mimetypes.guess_type(fpath)[0] or "application/octet-stream"
            fsize = os.path.getsize(fpath)
            range_hdr = self.headers.get("Range")
            if range_hdr and range_hdr.startswith("bytes="):
                rng = range_hdr.split("=")[1].split("-")
                start = int(rng[0]) if rng[0] else 0
                end = int(rng[1]) if (len(rng) > 1 and rng[1]) else fsize - 1
                end = min(end, fsize - 1)
                length = max(0, end - start + 1)
                self.send_response(206)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{fsize}")
                self.send_header("Content-Length", str(length))
                self.end_headers()
                with open(fpath, "rb") as f:
                    f.seek(start)
                    self.wfile.write(f.read(length))
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fsize))
            self.end_headers()
            with open(fpath, "rb") as f:
                self.wfile.write(f.read())
            return

        # Serve static frontend files
        rel = "index.html" if route in ("/", "") else route.lstrip("/")
        target = os.path.abspath(os.path.join(STATIC_DIR, rel))
        if not target.startswith(os.path.abspath(STATIC_DIR)) or not os.path.isfile(target):
            self.send_error(404, "Not found")
            return
        ctype = mimetypes.guess_type(target)[0] or "text/plain"
        with open(target, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8" if ctype.startswith("text/") or ctype.endswith("javascript") else ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        try:
            data = self._read_json()
        except Exception as e:
            return self._send_json({"ok": False, "error": f"JSON lỗi: {e}"}, 400)

        if route == "/api/search_wikimedia":
            imgs = search_wikimedia_images(data.get("query", ""), limit=int(data.get("limit", 4)))
            return self._send_json({"ok": True, "images": imgs})

        if route == "/api/upload_image":
            b64 = data.get("data_url", "")
            fname = re.sub(r"[^a-zA-Z0-9._-]+", "_", data.get("filename", "upload.jpg"))
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            raw = base64.b64decode(b64)
            out_p = os.path.join(UPLOAD_DIR, f"{int(time.time()*1000)}_{fname}")
            with open(out_p, "wb") as f:
                f.write(raw)
            return self._send_json({
                "ok": True,
                "local_path": out_p,
                "preview_url": "/api/media?path=" + urllib.parse.quote(out_p),
            })

        if route == "/api/generate_script":
            try:
                res = generate_script_with_gemini(
                    data.get("api_key", ""),
                    data.get("topic", ""),
                    data.get("mode", "history_vn"),
                    bool(data.get("auto_images", True)),
                )
                return self._send_json({"ok": True, "script": res})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, 400)

        if route == "/api/open_folder":
            vpath = data.get("video_path") or renderer.OUTPUT_DIR
            if os.path.isfile(vpath):
                subprocess.Popen(["explorer", f"/select,{os.path.normpath(vpath)}"])
            else:
                os.makedirs(renderer.OUTPUT_DIR, exist_ok=True)
                subprocess.Popen(["explorer", os.path.normpath(renderer.OUTPUT_DIR)])
            return self._send_json({"ok": True})

        if route == "/api/render_video":
            jid = f"job_{int(time.time()*1000)}"
            data["job_id"] = jid
            JOBS[jid] = {"status": "running", "message": "Đang khởi tạo tiến trình...", "percent": 2, "result": None, "error": None}

            def _worker():
                def _cb(msg, pct):
                    JOBS[jid]["message"] = msg
                    JOBS[jid]["percent"] = pct

                try:
                    res = renderer.render_project(data, progress_cb=_cb)
                    res["video_url"] = "/api/media?path=" + urllib.parse.quote(res["video_path"])
                    JOBS[jid]["status"] = "done"
                    JOBS[jid]["percent"] = 100
                    JOBS[jid]["message"] = "Xuất video hoàn tất!"
                    JOBS[jid]["result"] = res
                except Exception as ex:
                    JOBS[jid]["status"] = "error"
                    JOBS[jid]["error"] = str(ex)
                    JOBS[jid]["message"] = f"Lỗi: {ex}"

            threading.Thread(target=_worker, daemon=True).start()
            return self._send_json({"ok": True, "job_id": jid})

        self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)


def run_server(port=8765, open_browser=True):
    srv = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    url = f"http://127.0.0.1:{port}"
    print("=" * 60)
    print(f"  AI VIDEO STUDIO DANG CHAY TAI: {url}")
    print(f"  Thu muc luu video MP4:         {renderer.OUTPUT_DIR}")
    print("=" * 60)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nDa dung AI Video Studio.")


if __name__ == "__main__":
    no_open = "--no-browser" in sys.argv
    port_arg = 8765
    for a in sys.argv[1:]:
        if a.startswith("--port="):
            port_arg = int(a.split("=", 1)[1])
    run_server(port=port_arg, open_browser=not no_open)
