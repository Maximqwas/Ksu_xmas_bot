/* ============================================================================
 * Operation: Santa's Firewall // New Year 2027: Root Access
 * Клиентская логика интерактивного новогоднего CTF-квеста
 * ============================================================================ */

const QUEST_CONFIG = {
  // Должно совпадать с bot/.env
  newYearTargetISO: "2027-01-01T00:00:00+02:00",
  siteAccessKey: "GIFT-0509",
  flagLevel4: "NY2027{sql1_s4nt4_byp4ss}",
  flagLevel5: "NY2027{c00k13_m0nst3r_r00t}",
};

// Инициализация Telegram Mini App (если открыто внутри Telegram)
if (window.Telegram && window.Telegram.WebApp) {
  try {
    window.Telegram.WebApp.ready();
    window.Telegram.WebApp.expand();
  } catch (_) {}
}

// Тихий лог загрузки терминала (без прямых спойлеров)
console.log("%cSantaOS 2027.1 LTS — tty1 initialized", "color:#00f5d4;font-family:monospace;");

// ----------------------------------------------------------------------------
// 1. Анимация падающего снега
// ----------------------------------------------------------------------------
(function initSnow() {
  const canvas = document.getElementById("snow-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  const flakesCount = Math.min(95, Math.floor(width / 14));
  const flakes = Array.from({ length: flakesCount }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    r: Math.random() * 2.4 + 0.8,
    vy: Math.random() * 1.1 + 0.4,
    vx: Math.random() * 0.6 - 0.3,
    alpha: Math.random() * 0.6 + 0.25,
  }));

  window.addEventListener("resize", () => {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  });

  function draw() {
    ctx.clearRect(0, 0, width, height);
    for (const f of flakes) {
      f.y += f.vy;
      f.x += f.vx;
      if (f.y > height) {
        f.y = -5;
        f.x = Math.random() * width;
      }
      if (f.x > width) f.x = 0;
      if (f.x < 0) f.x = width;

      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(215, 245, 255, ${f.alpha})`;
      ctx.fill();
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

// ----------------------------------------------------------------------------
// 2. Таймер обратного отсчёта до Нового 2027 года
// ----------------------------------------------------------------------------
(function initCountdown() {
  const targetMs = new Date(QUEST_CONFIG.newYearTargetISO).getTime();
  const elDays = document.getElementById("cd-days");
  const elHours = document.getElementById("cd-hours");
  const elMins = document.getElementById("cd-mins");
  const elSecs = document.getElementById("cd-secs");
  if (!elDays) return;

  function tick() {
    const diff = Math.max(0, targetMs - Date.now());
    const totalSecs = Math.floor(diff / 1000);
    const days = Math.floor(totalSecs / 86400);
    const hours = Math.floor((totalSecs % 86400) / 3600);
    const mins = Math.floor((totalSecs % 3600) / 60);
    const secs = totalSecs % 60;

    elDays.textContent = String(days).padStart(2, "0");
    elHours.textContent = String(hours).padStart(2, "0");
    elMins.textContent = String(mins).padStart(2, "0");
    elSecs.textContent = String(secs).padStart(2, "0");
  }
  tick();
  setInterval(tick, 1000);
})();

// ----------------------------------------------------------------------------
// 3. Переключение вкладок + поддержка URL-хэшей (#admin-panel, #santa-cabinet)
// ----------------------------------------------------------------------------
const tabButtons = document.querySelectorAll(".tab-btn");
const panels = document.querySelectorAll(".panel");

function activateTab(tabName) {
  tabButtons.forEach((btn) => {
    const isTarget = btn.dataset.tab === tabName;
    btn.classList.toggle("active", isTarget);
    btn.setAttribute("aria-selected", String(isTarget));
  });
  panels.forEach((panel) => {
    panel.classList.toggle("active", panel.dataset.section === tabName);
  });
  if (tabName === "santa-cabinet") {
    checkCabinetAccess();
  }
}

tabButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.tab;
    activateTab(target);
    history.replaceState(null, "", `#${target}`);
  });
});

function syncTabFromHash() {
  const hash = window.location.hash.replace("#", "").trim();
  if (hash && document.querySelector(`.tab-btn[data-tab="${hash}"]`)) {
    activateTab(hash);
  }
}
window.addEventListener("hashchange", syncTabFromHash);
syncTabFromHash();

// ----------------------------------------------------------------------------
// 4. Уровень 1: Проверка ключа доступа и интерактивный терминал
// ----------------------------------------------------------------------------
const keyForm = document.getElementById("key-form");
const keyInput = document.getElementById("access-key-input");
const keyFeedback = document.getElementById("key-feedback");
const termOutput = document.getElementById("terminal-output");
const termForm = document.getElementById("terminal-form");
const termCmd = document.getElementById("terminal-cmd");

let terminalUnlocked = localStorage.getItem("ctf_key_unlocked") === "true";

function appendTerm(text, cls = "") {
  if (!termOutput) return;
  const line = document.createElement("div");
  line.className = `term-line ${cls}`.trim();
  line.textContent = text;
  termOutput.appendChild(line);
  termOutput.scrollTop = termOutput.scrollHeight;
}

if (terminalUnlocked) {
  appendTerm("[OK] Ключ доступа ранее подтверждён. Сессия активна.", "ok");
}

if (keyForm) {
  keyForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const val = keyInput.value.trim().toUpperCase();
    if (val === QUEST_CONFIG.siteAccessKey.toUpperCase()) {
      terminalUnlocked = true;
      localStorage.setItem("ctf_key_unlocked", "true");
      keyFeedback.className = "feedback ok";
      keyFeedback.textContent =
        "✅ Ключ принят! Терминал активирован. Загляни в исходный код страницы (F12 -> Elements) за Base64-флагом!";
      appendTerm(`[AUTH] Ключ ${val} подтверждён!`, "ok");
      appendTerm("[MISSION] Найди скрытый HTML-комментарий с Base64 и расшифруй командой `decode <строка>`.", "gold");
    } else {
      keyFeedback.className = "feedback err";
      keyFeedback.textContent =
        "❌ Неверный ключ. Ответь на вопросы 1 и 2 в Telegram-боте, чтобы получить ключ доступа.";
      appendTerm(`[WARN] Отклонён неверный ключ: ${val}`, "err");
    }
  });
}

if (termForm) {
  termForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const raw = termCmd.value.trim();
    termCmd.value = "";
    if (!raw) return;

    appendTerm(`$ ${raw}`, "muted");
    const [cmd, ...rest] = raw.split(/\s+/);
    const arg = rest.join(" ");

    // Принимаем ключ доступа напрямую в терминале (например: GIFT-0509 или unlock GIFT-0509)
    const rawUpper = raw.toUpperCase();
    const argUpper = arg.toUpperCase();
    const expectedKey = QUEST_CONFIG.siteAccessKey.toUpperCase();
    if (rawUpper === expectedKey || ((cmd.toLowerCase() === "unlock" || cmd.toLowerCase() === "key") && argUpper === expectedKey)) {
      terminalUnlocked = true;
      localStorage.setItem("ctf_key_unlocked", "true");
      if (keyFeedback) {
        keyFeedback.className = "feedback ok";
        keyFeedback.textContent = "✅ Ключ принят! Терминал активирован.";
      }
      appendTerm(`[AUTH] Ключ ${expectedKey} подтверждён! Доступ к терминалу открыт.`, "ok");
      appendTerm("[INFO] Попробуй команды `ls`, `cat readme.txt` или `help`.", "gold");
      return;
    }

    switch (cmd.toLowerCase()) {
      case "help":
        appendTerm("Доступные команды:");
        appendTerm("  help             — показать список команд");
        appendTerm("  status           — статус операции Santa's Firewall");
        appendTerm("  ls               — список файлов в директории");
        appendTerm("  cat readme.txt   — прочитать заметку");
        appendTerm("  decode <base64>  — декодировать строку Base64");
        appendTerm("  hint             — подсказка по Уровню 1");
        appendTerm("  clear            — очистить экран");
        break;
      case "status":
        appendTerm(
          terminalUnlocked
            ? "Статус: АВТОРИЗОВАН | Уровень 1 активен | Файрвол ждёт флаг NY2027{...}"
            : "Статус: ГОСТЬ | Введите ключ доступа из Telegram-бота в форму выше.",
          terminalUnlocked ? "ok" : "gold"
        );
        break;
      case "ls":
        appendTerm("readme.txt   robots.txt   olivie-recipe-backup.txt   krampus_note.log   vault_map.txt");
        break;
      case "cat":
        if (arg.toLowerCase() === "readme.txt") {
          appendTerm("Записка от помощника-эльфа: «Крампус стёр половину файлов, но я успел спрятать первый флаг прямо в HTML-коде этой страницы в Base64. Нажми F12 и восстанови его!»", "gold");
        } else if (arg.toLowerCase() === "robots.txt") {
          appendTerm("Файл доступен по адресу /robots.txt в браузере.", "ok");
        } else if (arg.toLowerCase() === "krampus_note.log") {
          appendTerm("[INTERCEPT 10.20.26.66] Узел /krampus-lair/ активен. Резервные копии перенесены в /north-pole-vault/ и /admin-backup/.", "err");
        } else if (arg.toLowerCase() === "vault_map.txt") {
          appendTerm("[DIR_INDEX] /admin-backup/ | /elf-diary/ | /north-pole-vault/ | /santa-logs/ | /krampus-lair/", "gold");
        } else if (arg.toLowerCase() === "olivie-recipe-backup.txt") {
          appendTerm("Файл доступен по прямому адресу /olivie-recipe-backup.txt в браузере.", "muted");
        } else {
          appendTerm(`cat: ${arg || "(пусто)"}: файл не найден или зашифрован`, "err");
        }
        break;
      case "decode":
        if (!arg) {
          appendTerm("Использование: decode <base64_строка>", "err");
        } else {
          try {
            const decoded = atob(arg);
            appendTerm(`[DECODED] => ${decoded}`, "ok");
          } catch (_) {
            appendTerm("Ошибка: некорректная строка Base64.", "err");
          }
        }
        break;
      case "hint":
        appendTerm("Подсказка: внимательно изучи исходный код страницы (F12 -> Elements) в районе терминала.", "gold");
        break;
      case "clear":
        termOutput.innerHTML = "";
        break;
      default:
        appendTerm(`Команда не найдена: ${cmd}. Введите 'help'.`, "err");
    }
  });
}

// ----------------------------------------------------------------------------
// 5. Уровень 4: Безопасная клиентская имитация SQL-инъекции
// ----------------------------------------------------------------------------
const sqliForm = document.getElementById("sqli-form");
const sqliUser = document.getElementById("sqli-user");
const sqliPass = document.getElementById("sqli-pass");
const sqlPreview = document.getElementById("sql-query-preview");
const sqliResult = document.getElementById("sqli-result");

function updateSqlPreview() {
  if (!sqlPreview) return;
  const u = sqliUser.value;
  const p = sqliPass.value;
  sqlPreview.textContent = `SELECT * FROM elves WHERE username = '${u}' AND password = '${p}';`;
}

if (sqliUser && sqliPass) {
  sqliUser.addEventListener("input", updateSqlPreview);
  sqliPass.addEventListener("input", updateSqlPreview);
}

// Проверяем популярные учебные шаблоны SQLi чисто на клиенте
function isClassicSqliPayload(input) {
  const s = input.trim().toLowerCase();
  if (!s) return false;
  const patterns = [
    /'\s*or\s+1\s*=\s*1/,
    /"\s*or\s+1\s*=\s*1/,
    /'\s*or\s*'1'\s*=\s*'1/,
    /'\s*or\s*'a'\s*=\s*'a/,
    /"\s*or\s*"1"\s*=\s*"1/,
    /'\s*or\s+true/,
    /admin'\s*--/,
    /santa'\s*--/,
    /'\s*--\s*$/,
    /'\s*#/,
    /'\s*or\s+''='/,
    /"\s*or\s+""="/,
  ];
  return patterns.some((re) => re.test(s));
}

if (sqliForm) {
  sqliForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const u = sqliUser.value;
    const p = sqliPass.value;

    if (isClassicSqliPayload(u) || isClassicSqliPayload(p)) {
      sqliResult.className = "feedback ok";
      sqliResult.innerHTML = `
        <div class="alert-box success">
          <h3>🔓 АВТОРИЗАЦИЯ ПРОЙДЕНА (Учебный обход SQLi)</h3>
          <p>Отличная работа! Запрос вернул запись <code>santa_root</code>. Вот твой 4-й флаг:</p>
          <div class="flag-banner">${QUEST_CONFIG.flagLevel4}</div>
          <p class="muted-small">Отправь этот флаг в Telegram-бот для перехода к Уровню 5!</p>
        </div>
      `;
    } else {
      sqliResult.className = "feedback err";
      sqliResult.textContent =
        "❌ Доступ запрещён: неверный логин или пароль. Подумай, как замкнуть кавычку и сделать условие WHERE всегда истинным (например, через OR 1=1 --).";
    }
  });
}

// ----------------------------------------------------------------------------
// 6. Уровень 5: Кабинет Санты (cookie / localStorage)
// ----------------------------------------------------------------------------
function getCookie(name) {
  const match = document.cookie.match(new RegExp("(^|;\\s*)" + name + "=([^;]+)"));
  return match ? decodeURIComponent(match[2]) : null;
}

function initCabinetDefaults() {
  if (localStorage.getItem("is_admin") === null) {
    localStorage.setItem("is_admin", "false");
  }
  if (!getCookie("role")) {
    document.cookie = "role=guest; path=/; SameSite=Lax";
  }
}

function checkCabinetAccess() {
  initCabinetDefaults();
  const lsAdmin = (localStorage.getItem("is_admin") || "false").trim().toLowerCase();
  const cookieRole = (getCookie("role") || "guest").trim().toLowerCase();

  const pillLs = document.getElementById("pill-localstorage");
  const pillCookie = document.getElementById("pill-cookie");
  const lockedBox = document.getElementById("cabinet-locked");
  const unlockedBox = document.getElementById("cabinet-unlocked");
  const flag5El = document.getElementById("flag5-display");

  if (!pillLs || !pillCookie) return;

  const isElevatedLs = lsAdmin === "true" || lsAdmin === "1";
  const isElevatedCookie = cookieRole === "admin" || cookieRole === "santa" || cookieRole === "root";

  pillLs.textContent = `localStorage.is_admin = ${lsAdmin}`;
  pillLs.classList.toggle("elevated", isElevatedLs);

  pillCookie.textContent = `cookie role = ${cookieRole}`;
  pillCookie.classList.toggle("elevated", isElevatedCookie);

  const granted = isElevatedLs || isElevatedCookie;
  lockedBox.classList.toggle("hidden", granted);
  unlockedBox.classList.toggle("hidden", !granted);
  if (flag5El) {
    flag5El.textContent = QUEST_CONFIG.flagLevel5;
  }
}

const btnCheckAccess = document.getElementById("btn-check-access");
const btnResetAccess = document.getElementById("btn-reset-access");

if (btnCheckAccess) {
  btnCheckAccess.addEventListener("click", checkCabinetAccess);
}

if (btnResetAccess) {
  btnResetAccess.addEventListener("click", () => {
    localStorage.setItem("is_admin", "false");
    document.cookie = "role=guest; path=/; SameSite=Lax";
    checkCabinetAccess();
  });
}

initCabinetDefaults();
checkCabinetAccess();
