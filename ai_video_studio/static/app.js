const state = {
  mode: "history_vn",
  slug: "Bi_An_Lich_Su",
  scenes: [],
  presets: {},
  lastVideoPath: "",
};

const $ = (id) => document.getElementById(id);

function showStatus(msg, isErr = false) {
  const el = $("aiStatus");
  el.textContent = msg;
  el.style.color = isErr ? "#f87171" : "#f0c264";
  el.classList.remove("hidden");
}

function updateDurationEstimate() {
  const words = state.scenes
    .map((s) => (s.narration || "").trim())
    .join(" ")
    .split(/\s+/)
    .filter(Boolean).length;
  const speed = parseInt($("speedInput").value) || 0;
  const wps = (state.mode === "history_vn" ? 3.3 : 2.75) * (1 + speed / 100);
  const sec = Math.max(3, Math.round(words / wps + state.scenes.length * 0.25));
  const badge = $("estDuration");
  badge.textContent = `Tổng: ${words} từ · Ước tính ~${sec} giây ${sec >= 23 && sec <= 38 ? "(Độ dài vàng Shorts ✓)" : ""}`;
}

function updateTagCounter() {
  const len = ($("metaTags").value || "").length;
  const el = $("tagCharCount");
  el.textContent = len;
  el.style.color = len > 495 ? "#f87171" : "#34d399";
}

function setMode(mode) {
  state.mode = mode;
  $("tabHistory").classList.toggle("active", mode === "history_vn");
  $("tabDoodle").classList.toggle("active", mode === "doodle_2d");
  $("btnAutoFetchAll").classList.toggle("hidden", mode !== "history_vn");
  if (mode === "history_vn" && $("voiceSelect").value.startsWith("en-")) {
    $("voiceSelect").value = "vi-VN-NamMinhNeural";
  } else if (mode === "doodle_2d" && $("voiceSelect").value.startsWith("vi-")) {
    $("voiceSelect").value = "en-US-AndrewNeural";
  }
  renderScenes();
  updateDurationEstimate();
}

function renderScenes() {
  const box = $("scenesContainer");
  box.innerHTML = "";
  state.scenes.forEach((sc, idx) => {
    const div = document.createElement("div");
    div.className = "scene-item";

    const isHistory = state.mode === "history_vn";
    const hookLabel = isHistory
      ? idx === 0
        ? "⚡ Câu Hook Vàng 2.5s Đầu (6–8 chữ IN HOA — quyết định tỷ lệ Ở lại xem!)"
        : "Chữ tiêu đề phụ (Để trống để không bị ngộp chữ)"
      : "Tiêu đề chữ đỏ trên đỉnh cảnh Doodle";

    const mediaControls = isHistory
      ? `
        <div class="wiki-row">
          <input type="text" class="sc-wiki" placeholder="Từ khóa tìm ảnh thật bằng tiếng Anh (VD: Ho Dynasty Citadel)" value="${escapeAttr(sc.wiki_query || "")}" />
          <button class="btn btn-ghost sc-search-btn" type="button">🔍 Tìm ảnh thật</button>
        </div>
        <div class="thumbs-strip sc-thumbs"></div>
      `
      : `
        <div style="margin-top:8px;">
          <label>Bố cục chuyển động Doodle 2D (24fps)</label>
          <select class="sc-preset">
            <option value="mystery_night" ${sc.doodle_preset === "mystery_night" ? "selected" : ""}>🌌 Đêm Bí Ẩn + Nhân vật chính & Dấu "?" lớn</option>
            <option value="cave_discovery" ${sc.doodle_preset === "cave_discovery" ? "selected" : ""}>🔦 Nhà Thám Hiểm + Cửa Hang Cổ Đại</option>
            <option value="ancient_savanna" ${sc.doodle_preset === "ancient_savanna" ? "selected" : ""}>🔥 Lửa Trại Tiền Sử: Người Cổ Đại & Hiện Đại</option>
            <option value="ghost_dna" ${sc.doodle_preset === "ghost_dna" ? "selected" : ""}>👻 Tổ Tiên Bóng Ma & Bí Ẩn Di Truyền</option>
            <option value="science_compare" ${sc.doodle_preset === "science_compare" ? "selected" : ""}>🔬 Nhà Khoa Học & Bảng Giải Mã</option>
            <option value="outdoor_map" ${sc.doodle_preset === "outdoor_map" ? "selected" : ""}>🗺️ Khảo Cổ Ngoài Trời Ban Ngày</option>
          </select>
        </div>
      `;

    const rightBox = isHistory
      ? `
        <div class="preview-box sc-dropzone">
          ${
            sc.preview_url
              ? `<img src="${sc.preview_url}" alt="preview" />`
              : `<div class="preview-placeholder">Chưa có ảnh<br/>Bấm <b>Tìm ảnh thật</b> hoặc kéo thả ảnh vào đây</div>`
          }
          <label class="upload-lbl">
            📁 Chọn ảnh từ máy
            <input type="file" accept="image/*" class="sc-file" hidden />
          </label>
        </div>
      `
      : `
        <div class="preview-box">
          <div class="preview-placeholder">✏️ <b>Doodle 2D Động</b><br/>Tự động vẽ nhân vật chớp mắt, rung nét bút & phụ đề 24fps</div>
        </div>
      `;

    div.innerHTML = `
      <div>
        <div class="scene-head">
          <span class="scene-num">CẢNH ${idx + 1} ${idx === 0 ? "· MỞ ĐẦU GIỮ CHÂN" : idx === state.scenes.length - 1 ? "· KẾT & KÍCH BÌNH LUẬN" : ""}</span>
          <div class="scene-actions">
            <button type="button" class="sc-up" title="Lên">▲</button>
            <button type="button" class="sc-down" title="Xuống">▼</button>
            <button type="button" class="sc-del" title="Xóa cảnh">✕</button>
          </div>
        </div>
        <label>${hookLabel}</label>
        <input type="text" class="sc-hook" value="${escapeAttr(sc.hook || "")}" placeholder="${idx === 0 ? "VD: GHÉP ĐÁ 20 TẤN KHÔNG XI MĂNG?" : ""}" />
        <label style="margin-top:8px;">Lời đọc (Tự tách phụ đề động 4–6 chữ/nhịp chuẩn vùng an toàn Shorts)</label>
        <textarea class="sc-narr" rows="2">${escapeHtml(sc.narration || "")}</textarea>
        ${mediaControls}
      </div>
      ${rightBox}
    `;

    // Bind events
    div.querySelector(".sc-hook").addEventListener("input", (e) => {
      sc.hook = e.target.value;
    });
    div.querySelector(".sc-narr").addEventListener("input", (e) => {
      sc.narration = e.target.value;
      updateDurationEstimate();
    });
    div.querySelector(".sc-up").addEventListener("click", () => {
      if (idx > 0) {
        [state.scenes[idx - 1], state.scenes[idx]] = [state.scenes[idx], state.scenes[idx - 1]];
        renderScenes();
      }
    });
    div.querySelector(".sc-down").addEventListener("click", () => {
      if (idx < state.scenes.length - 1) {
        [state.scenes[idx + 1], state.scenes[idx]] = [state.scenes[idx], state.scenes[idx + 1]];
        renderScenes();
      }
    });
    div.querySelector(".sc-del").addEventListener("click", () => {
      if (state.scenes.length > 1) {
        state.scenes.splice(idx, 1);
        renderScenes();
        updateDurationEstimate();
      }
    });

    if (isHistory) {
      const wikiInp = div.querySelector(".sc-wiki");
      const thumbsEl = div.querySelector(".sc-thumbs");
      wikiInp.addEventListener("input", (e) => (sc.wiki_query = e.target.value));

      div.querySelector(".sc-search-btn").addEventListener("click", async (e) => {
        const btn = e.currentTarget;
        btn.disabled = true;
        btn.textContent = "Đang tìm...";
        try {
          const r = await postJSON("/api/search_wikimedia", { query: sc.wiki_query || $("topicInput").value, limit: 4 });
          thumbsEl.innerHTML = "";
          if (r.images && r.images.length) {
            r.images.forEach((im, k) => {
              const imgTag = document.createElement("img");
              imgTag.src = im.preview_url;
              imgTag.title = im.title;
              if (k === 0 && !sc.image_path) {
                sc.image_path = im.local_path;
                sc.preview_url = im.preview_url;
              }
              if (sc.image_path === im.local_path) imgTag.classList.add("selected");
              imgTag.addEventListener("click", () => {
                sc.image_path = im.local_path;
                sc.preview_url = im.preview_url;
                renderScenes();
              });
              thumbsEl.appendChild(imgTag);
            });
            renderScenes();
          } else {
            showStatus("Không tìm thấy ảnh Wikimedia cho từ khóa này — hãy thử từ khóa tiếng Anh ngắn gọn hơn.", true);
          }
        } finally {
          btn.disabled = false;
          btn.textContent = "🔍 Tìm ảnh thật";
        }
      });

      const fileInp = div.querySelector(".sc-file");
      fileInp.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) uploadSceneFile(sc, e.target.files[0]);
      });

      const dz = div.querySelector(".sc-dropzone");
      dz.addEventListener("dragover", (e) => e.preventDefault());
      dz.addEventListener("drop", (e) => {
        e.preventDefault();
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
          uploadSceneFile(sc, e.dataTransfer.files[0]);
        }
      });
    } else {
      div.querySelector(".sc-preset").addEventListener("change", (e) => {
        sc.doodle_preset = e.target.value;
      });
    }

    box.appendChild(div);
  });
}

async function uploadSceneFile(sc, file) {
  const reader = new FileReader();
  reader.onload = async () => {
    const r = await postJSON("/api/upload_image", {
      filename: file.name,
      data_url: reader.result,
    });
    if (r.ok) {
      sc.image_path = r.local_path;
      sc.preview_url = r.preview_url;
      renderScenes();
    }
  };
  reader.readAsDataURL(file);
}

function escapeHtml(s) {
  return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}
function escapeAttr(s) {
  return escapeHtml(s).replace(/"/g, "&quot;");
}

async function postJSON(url, body) {
  const resp = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return resp.json();
}

function loadScriptData(d) {
  if (d.mode) setMode(d.mode);
  if (d.aspect) $("aspectSelect").value = d.aspect;
  if (d.voice) $("voiceSelect").value = d.voice;
  if (d.speed_pct != null) {
    $("speedInput").value = d.speed_pct;
    $("speedVal").textContent = (d.speed_pct >= 0 ? "+" : "") + d.speed_pct + "%";
  }
  state.slug = d.slug || "Bi_An_Video";
  $("metaTitle").value = d.title || "";
  $("metaDesc").value = d.description || "";
  $("metaTags").value = d.tags || "";
  state.scenes = (d.scenes || []).map((s) => ({ ...s }));
  renderScenes();
  updateDurationEstimate();
  updateTagCounter();
}

// ---------------- Event Bindings ----------------
window.addEventListener("DOMContentLoaded", async () => {
  const savedKey = localStorage.getItem("gemini_api_key") || "";
  $("apiKeyInput").value = savedKey;
  $("apiKeyInput").addEventListener("change", (e) => {
    localStorage.setItem("gemini_api_key", e.target.value.trim());
  });

  $("tabHistory").addEventListener("click", () => setMode("history_vn"));
  $("tabDoodle").addEventListener("click", () => setMode("doodle_2d"));

  $("speedInput").addEventListener("input", (e) => {
    const v = parseInt(e.target.value) || 0;
    $("speedVal").textContent = (v >= 0 ? "+" : "") + v + "%";
    updateDurationEstimate();
  });
  $("metaTags").addEventListener("input", updateTagCounter);

  document.querySelectorAll(".copy-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = $(btn.dataset.copy);
      navigator.clipboard.writeText(target.value || "");
      const old = btn.textContent;
      btn.textContent = "Đã copy ✓";
      setTimeout(() => (btn.textContent = old), 1400);
    });
  });

  $("btnAddScene").addEventListener("click", () => {
    state.scenes.push({ hook: "", narration: "", wiki_query: "", doodle_preset: "mystery_night" });
    renderScenes();
    updateDurationEstimate();
  });

  // Load presets from backend & initialize default preset
  const pr = await (await fetch("/api/presets")).json();
  if (pr.ok) {
    state.presets = pr.presets;
    loadScriptData(state.presets["ho_citadel_vn"]);
  }

  $("presetSelect").addEventListener("change", (e) => {
    const k = e.target.value;
    if (k && state.presets[k]) {
      loadScriptData(state.presets[k]);
      showStatus("Đã nạp kịch bản mẫu! Bấm 'Tự lấy ảnh tư liệu thật cho mọi cảnh' rồi bấm 'Xuất Video MP4'.");
    }
  });

  $("btnAutoFetchAll").addEventListener("click", async () => {
    const btn = $("btnAutoFetchAll");
    btn.disabled = true;
    btn.textContent = "⏳ Đang tải ảnh tư liệu thật...";
    try {
      for (let i = 0; i < state.scenes.length; i++) {
        const sc = state.scenes[i];
        const q = sc.wiki_query || $("topicInput").value || $("metaTitle").value;
        if (!q) continue;
        const r = await postJSON("/api/search_wikimedia", { query: q, limit: 1 });
        if (r.images && r.images[0]) {
          sc.image_path = r.images[0].local_path;
          sc.preview_url = r.images[0].preview_url;
          renderScenes();
        }
      }
      showStatus("Đã tự động lấy ảnh tư liệu thật từ Wikimedia/Wikipedia cho các cảnh!");
    } finally {
      btn.disabled = false;
      btn.textContent = "🖼️ Tự lấy ảnh tư liệu thật cho mọi cảnh";
    }
  });

  $("btnGenerateAI").addEventListener("click", async () => {
    const topic = $("topicInput").value.trim();
    const apiKey = $("apiKeyInput").value.trim();
    if (!topic) return showStatus("Hãy nhập chủ đề bí ẩn bạn muốn làm vào ô Chủ đề!", true);
    localStorage.setItem("gemini_api_key", apiKey);

    const btn = $("btnGenerateAI");
    btn.disabled = true;
    btn.textContent = "⏳ AI đang viết kịch bản & tải ảnh thật...";
    showStatus("Đang gọi Gemini AI viết kịch bản chuẩn giữ chân >70% và tự tải ảnh tư liệu...");
    try {
      const r = await postJSON("/api/generate_script", {
        api_key: apiKey,
        topic,
        mode: state.mode,
        auto_images: true,
      });
      if (!r.ok) return showStatus(r.error || "Lỗi gọi AI", true);
      loadScriptData({ ...r.script, mode: state.mode });
      showStatus("Đã tạo xong kịch bản, ảnh tư liệu và bộ SEO YouTube! Kiểm tra rồi bấm Xuất Video MP4.");
    } finally {
      btn.disabled = false;
      btn.textContent = "✨ AI Tự Viết Kịch Bản + Tìm Ảnh Tư Liệu Thật";
    }
  });

  $("btnCopyPrompt").addEventListener("click", () => {
    const topic = $("topicInput").value.trim() || "[ĐIỀN CHỦ ĐỀ BÍ ẨN LỊCH SỬ VÀO ĐÂY]";
    const promptTxt = `Hãy viết kịch bản YouTube Shorts 28-32 giây (5 cảnh, 100 từ tiếng Việt) cho kênh @NhungDieuBiAnAI về chủ đề: "${topic}".
Yêu cầu: Cảnh 1 có 'hook' 6-8 chữ IN HOA gây tò mò cực mạnh; Cảnh 2-5 'hook' để rỗng ""; Cảnh 5 kết bằng câu hỏi chia 2 phe kích bình luận; số trong title/description viết bằng chữ số; tags dưới 450 ký tự; mỗi cảnh có 'wiki_query' tiếng Anh để tìm ảnh thật trên Wikimedia.
Chỉ trả về JSON thuần:
{"slug":"Ten_Khong_Dau","title":"... #Shorts","description":"...","tags":"...","scenes":[{"hook":"...","narration":"...","wiki_query":"..."}]}`;
    navigator.clipboard.writeText(promptTxt);
    showStatus("Đã copy Prompt! Dán vào ChatGPT/Claude lấy mã JSON rồi bấm nút 'Dán JSON kịch bản' bên cạnh.");
  });

  $("btnImportJson").addEventListener("click", () => $("jsonModal").classList.remove("hidden"));
  $("btnCloseModal").addEventListener("click", () => $("jsonModal").classList.add("hidden"));
  $("btnConfirmJson").addEventListener("click", () => {
    try {
      const raw = $("jsonPasteArea").value.trim().replace(/^```json\s*|\s*```$/g, "");
      const obj = JSON.parse(raw);
      loadScriptData(obj);
      $("jsonModal").classList.add("hidden");
      showStatus("Đã nạp JSON kịch bản thành công! Bấm 'Tự lấy ảnh tư liệu thật' nếu cần.");
    } catch (e) {
      alert("JSON không hợp lệ: " + e.message);
    }
  });

  $("btnRender").addEventListener("click", async () => {
    const btn = $("btnRender");
    btn.disabled = true;
    $("progressBox").classList.remove("hidden");
    $("resultBox").classList.add("hidden");
    $("progFill").style.width = "3%";
    $("progText").textContent = "Đang gửi yêu cầu render...";
    $("progPct").textContent = "3%";

    const payload = {
      mode: state.mode,
      aspect: $("aspectSelect").value,
      voice: $("voiceSelect").value,
      speed_pct: parseInt($("speedInput").value) || 8,
      use_bgm: $("bgmCheck").checked,
      bgm_vol: (parseInt($("bgmVolInput").value) || 16) / 100.0,
      slug: state.slug,
      scenes: state.scenes,
    };

    const r = await postJSON("/api/render_video", payload);
    if (!r.ok) {
      btn.disabled = false;
      return showStatus(r.error || "Lỗi render", true);
    }

    const jid = r.job_id;
    const timer = setInterval(async () => {
      const st = await (await fetch(`/api/job_status?id=${encodeURIComponent(jid)}`)).json();
      if (!st.ok) return;
      $("progFill").style.width = `${st.percent || 0}%`;
      $("progText").textContent = st.message || "";
      $("progPct").textContent = `${st.percent || 0}%`;

      if (st.status === "done") {
        clearInterval(timer);
        btn.disabled = false;
        state.lastVideoPath = st.result.video_path;
        $("resultBox").classList.remove("hidden");
        $("videoPlayer").src = st.result.video_url + "&t=" + Date.now();
        $("btnDownloadMp4").href = st.result.video_url;
        $("resMeta").textContent = `✓ Đã lưu: ${st.result.video_path} (${st.result.duration_sec}s · ${st.result.size_mb} MB)`;
      } else if (st.status === "error") {
        clearInterval(timer);
        btn.disabled = false;
        showStatus(st.error || "Lỗi xuất video", true);
      }
    }, 900);
  });

  $("btnOpenFolder").addEventListener("click", () => {
    postJSON("/api/open_folder", { video_path: state.lastVideoPath });
  });
});
