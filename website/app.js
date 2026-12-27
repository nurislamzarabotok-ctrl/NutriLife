(function () {
  const CFG = window.NUTRILIFE_CONFIG || { BOT_USERNAME: "NutriLife_kz_bot" };

  const I18N = {
    ru: {
      splash_kicker: "ТВОЙ ПУТЬ К ЛЁГКОСТИ И ГАРМОНИИ",
      splash_sub: "21 день живых рецептов • 10 медитативных звуков • Умный ИИ-помощник",
      veg_hint: "Покрути 3D-авокадо пальцем ↻",
      splash_swipe: "Свайпните вверх, чтобы войти",
      nav_book: "Книга",
      nav_sounds: "Звуки",
      nav_ai: "ИИ-помощник",
      nav_offer: "4 990 ₸",
      hero_badge: "🌿 21-дневная система нутрициологии • RU / KZ",
      hero_title: "Похудей вкусно, наладь сон и почувствуй лёгкость уже за 21 день",
      hero_lead:
        "Готовое пошаговое меню без голодовок и срывов, 10 медитативных звуков для фонового прослушивания и персональный ИИ-нутрициолог прямо в твоём Telegram — навсегда.",
      cta_main: "Забрать всё за 4 990 ₸ →",
      cta_preview: "Полистать книгу бесплатно",
      metric_days: "день меню RU + KZ",
      metric_sounds: "звуков медитации",
      metric_ai: "ИИ-помощник",
      hero_3d_badge: "✨ Крутится при свайпе и прокрутке",
      fc1_title: "Только масло Гхи и живые продукты",
      fc1_sub: "Запуск желчеоттока и ИГ 16/8",
      fc2_title: "Глубокий сон к 22:00",
      fc2_sub: "Фоновое аудио с выключенным экраном",
      why_eyebrow: "ПОЧЕМУ NUTRILIFE РАБОТАЕТ",
      why_title: "Не очередная жёсткая диета, а умная система заботы о себе",
      why1_t: "Еда, которую хочется есть",
      why1_d:
        "Запечённые овощи с яйцом, нежная рыба на пару, гречка с грибами, сырники без муки и традиционные блюда — без чувства голода.",
      why2_t: "Антистресс и сон без срывов",
      why2_d:
        "Срывы на сладкое происходят из-за стресса и недосыпа. 10 звуков природы, дождя и музыки мягко снижают кортизол и усыпляют к 22:00.",
      why3_t: "ИИ, который знает каждый рецепт",
      why3_d:
        "Не знаете, чем заменить продукт или какой звук включить вечером? ИИ-помощник отвечает мгновенно на русском и казахском языке.",
      book_eyebrow: "ИНТЕРАКТИВНАЯ КНИГА РЕЦЕПТОВ (RU / KZ)",
      book_title: "Полистай книгу «Нутри Рецепты» прямо сейчас",
      book_sub:
        "Свайпай страницы влево/вправо или нажимай на углы книги. Дни 1 и 2 открыты полностью — оцени качество программы!",
      unlocked_badge: "✨ Полный доступ NutriLife активирован — все 21 день, правила и гид по ГИ открыты!",
      tab_cover: "Обложка",
      tab_w1: "Неделя 1",
      tab_w2: "Неделя 2",
      tab_w3: "Неделя 3 (ИГ)",
      tab_rules: "Правила",
      tab_gi: "ГИ-Гид",
      tab_quote: "Цитата",
      btn_prev: "Назад",
      btn_next: "Листать",
      sounds_eyebrow: "10 МЕДИТАТИВНЫХ ЗВУКОВ • 4 КАТЕГОРИИ",
      sounds_title: "Звуки, которые работают даже при выключенном экране",
      sounds_sub:
        "В Telegram-боте каждый трек разложен по категориям и играет в фоновом режиме — включай перед сном в 22:00, на прогулке или во время завтрака.",
      ai_eyebrow: "ЖИВОЙ ИИ-ПОМОЩНИК NUTRILIFE",
      ai_title: "Спроси ИИ прямо сейчас — он знает все 21 день меню и каждый звук",
      ai_sub:
        "Попробуй задать вопрос на русском или казахском: ИИ объяснит свойства блюд, подскажет звук для сна или подберёт план под твою цель.",
      ai_online: "Онлайн • Нутрициология и медитации (RU/KZ)",
      ai_placeholder: "Например: какой звук поможет уснуть в 22:00?",
      offer_tag: "🔥 СПЕЦИАЛЬНАЯ ЦЕНА ЗА ВЕСЬ ПАКЕТ",
      offer_title: "Начни свои 21 день обновления сегодня",
      vl1_t: "Интерактивная книга «Нутри Рецепты» (RU + KZ) + 2 PDF",
      vl1_d: "Все 21 день, рецепты на Гхи, ИГ 16/8, золотые правила и гид по ГИ",
      vl2_t: "10 медитативных звуков в 4 категориях",
      vl2_d: "Море, дождь, лес, музыка и 9-минутный трек глубокого сна в фоне",
      vl3_t: "Личный ИИ-помощник в Telegram 24/7",
      vl3_d: "Полный доступ к заменам продуктов, свойствам блюд и подбору звуков",
      vl4_t: "Код восстановления доступа + анонимная поддержка",
      vl4_d: "Доступ не потеряется даже при смене аккаунта Telegram",
      vl_free: "Бонус",
      price_note: "Разовая оплата через Kaspi • Доступ навсегда",
      offer_cta: "Купить в Telegram →",
      guarantee_text:
        "Гарантия возврата 24 часа: если поймёте, что формат вам не подходит — просто нажмите «Поддержка / Возврат» внутри бота, и мы вернём 100% оплаты.",
      footer_quote: "Забота о теле и спокойствие ума каждый день.",
      footer_btn: "Перейти в Telegram-бот →",
      sticky_label: "Всё включено (RU + KZ)",
      sticky_btn: "Открыть в Telegram →",
      ai_welcome:
        "Привет! Я ИИ-помощник NutriLife 🌿 Знаю все 21 день нашего меню (RU/KZ), золотые правила и все 10 медитативных звуков. Спроси меня про любой рецепт или звук!",
      ai_chips: [
        "Какой звук поможет уснуть в 22:00?",
        "Что в меню на завтрак в 1-й день?",
        "Какие продукты запрещены при инсулинорезистентности?",
        "Зачем замачивать орехи и крупы?",
      ],
      locked_title: "Полный рецепт открыт в пакете NutriLife",
      locked_desc:
        "Откройте все 21 день меню на русском и казахском, 2 PDF-книги, 10 медитативных звуков в фоне и полного ИИ-помощника.",
      locked_btn: "Открыть всё за 4 990 ₸ →",
      day_prefix: "День",
      benefit_label: "Польза дня:",
      cover_edition: "ИНТЕРАКТИВНОЕ ИЗДАНИЕ • RU / KZ",
      cover_title: "Нутри Рецепты",
      cover_sub: "21-дневная система мягкого снижения веса, здорового желчеоттока и интервального питания 16/8",
      cover_hint: "Свайпните влево или нажмите «Листать →»",
      rules_title: "10 золотых правил NutriLife",
      rules_locked_note: "Ещё 7 важных правил открыты в полной версии книги в Telegram-боте.",
      gi_locked_title: "Полный список продуктов с низким и высоким ГИ",
      best_for_label: "Лучше всего для:",
    },
    kz: {
      splash_kicker: "ЖЕҢІЛДІК ПЕН ҮЙЛЕСІМГЕ ЖОЛ",
      splash_sub: "21 күндік пайдалы мәзір • 10 медитациялық дыбыс • Ақылды ИИ-көмекші",
      veg_hint: "3D-авокадоны саусақпен айналдыр ↻",
      splash_swipe: "Ашу үшін жоғары сырғытыңыз",
      nav_book: "Кітап",
      nav_sounds: "Дыбыстар",
      nav_ai: "ИИ-көмекші",
      nav_offer: "4 990 ₸",
      hero_badge: "🌿 21 күндік нутрициология жүйесі • RU / KZ",
      hero_title: "Дәмді тамақтанып арықта, ұйқыңды ретте және 21 күнде жеңілдік сезін",
      hero_lead:
        "Аштықсыз дайын 21 күндік мәзір, фондық режимде ойнайтын 10 медитациялық дыбыс және Telegram-дағы жеке ИИ-нутрициолог — мәңгілік доступпен.",
      cta_main: "Барлығын 4 990 ₸-ге алу →",
      cta_preview: "Кітапты тегін парақтап көру",
      metric_days: "күндік мәзір RU + KZ",
      metric_sounds: "медитация дыбысы",
      metric_ai: "ИИ-көмекші",
      hero_3d_badge: "✨ Свайп пен айналдыруда қозғалады",
      fc1_title: "Тек Гхи майы мен табиғи тағам",
      fc1_sub: "Өт айдау және 16/8 интервалды ашығу",
      fc2_title: "Түнгі 22:00-де терең ұйқы",
      fc2_sub: "Экран сөнгенде де ойнайтын аудио",
      why_eyebrow: "НЕГЕ NUTRILIFE НӘТИЖЕ БЕРЕДІ",
      why_title: "Қатаң диета емес — өзіңе деген ақылды қамқорлық жүйесі",
      why1_t: "Сүйсініп жейтін тағамдар",
      why1_d:
        "Пештегі көкөністер, буға піскен балық, саңырауқұлақты қарақұмық, ұнсыз сырниктер және ұлттық тағамдар — аштықсыз.",
      why2_t: "Антистресс және тәттіге құмарлықты басу",
      why2_d:
        "Тәттіге тарту күйзелістен болады. Табиғат, жаңбыр мен әуеннің 10 дыбысы кортизолды түсіріп, 22:00-де жайлы ұйықтатады.",
      why3_t: "Әр рецептті білетін ИИ-көмекші",
      why3_d:
        "Өнімді немен алмастыру керек немесе кешке қай дыбысты қосу керек? ИИ-көмекші қазақ және орыс тілінде лезде жауап береді.",
      book_eyebrow: "ИНТЕРАКТИВТІ РЕЦЕПТІЛЕР КІТАБЫ (RU / KZ)",
      book_title: "«Нутри Рецептілер» кітабын дәл қазір парақтап көр",
      book_sub:
        "Беттерді солға/оңға сырғытыңыз немесе бұрыштарын басыңыз. 1-ші және 2-ші күндер толық ашық!",
      unlocked_badge: "✨ NutriLife толық доступы белсенді — барлық 21 күн, ережелер және ГИ гиді ашық!",
      tab_cover: "Мұқаба",
      tab_w1: "1-апта",
      tab_w2: "2-апта",
      tab_w3: "3-апта (ИА)",
      tab_rules: "Ережелер",
      tab_gi: "ГИ-Гид",
      tab_quote: "Дәйексөз",
      btn_prev: "Артқа",
      btn_next: "Келесі бет",
      sounds_eyebrow: "10 МЕДИТАЦИЯЛЫҚ ДЫБЫС • 4 САНАТ",
      sounds_title: "Телефон экраны сөнгенде де ойнайтын тыныштық дыбыстары",
      sounds_sub:
        "Telegram-ботта барлық трек санат бойынша реттелген және фондық режимде ойнайды — 22:00 ұйқы алдында немесе серуенде қосыңыз.",
      ai_eyebrow: "ТІКЕЛЕЙ NUTRILIFE ИИ-КӨМЕКШІСІ",
      ai_title: "ИИ-ден дәл қазір сұра — ол 21 күндік мәзір мен барлық дыбысты біледі",
      ai_sub:
        "Қазақша немесе орысша сұрақ қойып көр: ИИ тағамдардың пайдасын түсіндіріп, мақсатыңа сай рецепт пен дыбыс таңдап береді.",
      ai_online: "Онлайн • Нутрициология және медитация (RU/KZ)",
      ai_placeholder: "Мысалы: 22:00-де тез ұйықтауға қай дыбыс көмектеседі?",
      offer_tag: "🔥 БҮКІЛ ПАКЕТКЕ АРНАЙЫ БАҒА",
      offer_title: "21 күндік жаңаруыңды бүгін баста",
      vl1_t: "Интерактивті «Нутри Рецептілер» кітабы (RU + KZ) + 2 PDF",
      vl1_d: "Барлық 21 күн, Гхи рецептілері, 16/8 ашығу, алтын ережелер және ГИ гиді",
      vl2_t: "4 санаттағы 10 медитациялық дыбыс",
      vl2_d: "Теңіз, жаңбыр, орман, әуен және түнгі 9 минуттық терең ұйқы трегі",
      vl3_t: "Telegram-дағы жеке ИИ-көмекші 24/7",
      vl3_d: "Өнім алмастыру, тағам қасиеттері және жеке кеңестер",
      vl4_t: "Доступты қалпына келтіру коды + анонимді қолдау",
      vl4_d: "Telegram аккаунтыңызды ауыстырсаңыз да материалдар сақталады",
      vl_free: "Сыйлық",
      price_note: "Kaspi арқылы бір реттік төлем • Мәңгілік доступ",
      offer_cta: "Telegram-нан сатып алу →",
      guarantee_text:
        "24 сағаттық қайтару кепілдігі: егер формат сізге сай келмесе — бот ішіндегі «Қолдау / Қайтару» батырмасын басыңыз, 100% қаражатты қайтарамыз.",
      footer_quote: "Күн сайын тән саулығы мен жан тыныштығы.",
      footer_btn: "Telegram-ботқа өту →",
      sticky_label: "Бәрі кіреді (RU + KZ)",
      sticky_btn: "Telegram-да ашу →",
      ai_welcome:
        "Сәлем! Мен NutriLife ИИ-көмекшісімін 🌿 21 күндік мәзірді (RU/KZ), алтын ережелерді және 10 медитациялық дыбысты толық білемін. Кез келген сұрағыңды қой!",
      ai_chips: [
        "22:00-де тез ұйықтауға қай дыбыс көмектеседі?",
        "1-күннің таңғы асында не бар?",
        "Инсулинорезистенттілікте не жеуге болмайды?",
        "Жарма мен жаңғақты неге жібіту керек?",
      ],
      locked_title: "Толық рецепт NutriLife пакетінде ашылады",
      locked_desc:
        "Қазақша және орысша 21 күндік толық мәзірді, 2 PDF-кітапты, 10 медитациялық дыбысты және ИИ-көмекшіні ашыңыз.",
      locked_btn: "Барлығын 4 990 ₸-ге ашу →",
      day_prefix: "Күн",
      benefit_label: "Күннің пайдасы:",
      cover_edition: "ИНТЕРАКТИВТІ БАСЫЛЫМ • RU / KZ",
      cover_title: "Нутри Рецептілер",
      cover_sub: "Артық салмақтан жұмсақ арылу, өт айдау және 16/8 интервалды тамақтанудың 21 күндік жүйесі",
      cover_hint: "Солға сырғытыңыз немесе «Келесі бет →» басыңыз",
      rules_title: "NutriLife-тың 10 алтын ережесі",
      rules_locked_note: "Қалған 7 маңызды ереже Telegram-боттағы толық нұсқада ашылады.",
      gi_locked_title: "Төмен және жоғары ГИ өнімдерінің толық тізімі",
      best_for_label: "Қай кезде тиімді:",
    },
  };

  let state = {
    lang: "ru",
    catalog: null,
    unlocked: false,
    token: "",
    currentPage: 0, // 0=cover, 1..21=days, 22=rules, 23=GI, 24=quote
    totalPages: 25,
    activeSoundCat: "water",
    isFlipping: false,
  };

  function getBotUrl(startParam = "buy") {
    const u = (CFG.BOT_USERNAME || "NutriLife_kz_bot").replace(/^@/, "");
    return `https://t.me/${encodeURIComponent(u)}?start=${encodeURIComponent(startParam)}`;
  }

  function updateBuyLinks() {
    const url = getBotUrl("buy_" + state.lang);
    document.querySelectorAll(".js-buy-link").forEach((a) => {
      a.setAttribute("href", url);
    });
  }

  function applyI18n() {
    const dict = I18N[state.lang];
    document.documentElement.lang = state.lang === "kz" ? "kk" : "ru";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (dict[k]) el.textContent = dict[k];
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const k = el.getAttribute("data-i18n-placeholder");
      if (dict[k]) el.setAttribute("placeholder", dict[k]);
    });
    document.querySelectorAll(".lang-btn, .lang-chip").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === state.lang);
    });
    updateBuyLinks();
    renderAiChips();
    if (state.catalog) {
      renderBookPage(state.currentPage, false);
      renderSoundSection();
    }
  }

  /* ================= WELCOME SPLASH SWIPE-UP ================= */
  function setupSplash() {
    const splash = document.getElementById("welcome-splash");
    if (!splash) return;
    if (document.body.classList.contains("app-mode")) {
      splash.classList.add("dismissed");
      return;
    }
    document.body.classList.add("splash-locked");

    let startY = null;
    const dismiss = () => {
      splash.classList.add("dismissed");
      document.body.classList.remove("splash-locked");
      heroVeg?.boostSpin(0.28);
    };

    document.getElementById("dismiss-splash-btn")?.addEventListener("click", dismiss);

    splash.addEventListener("touchstart", (e) => {
      if (e.target.closest("#splash-veg-canvas")) return;
      startY = e.touches[0].clientY;
    }, { passive: true });

    splash.addEventListener("touchmove", (e) => {
      if (startY === null) return;
      const dy = startY - e.touches[0].clientY;
      if (dy > 48) {
        startY = null;
        dismiss();
      }
    }, { passive: true });

    splash.addEventListener("wheel", (e) => {
      if (e.deltaY > 25) dismiss();
    }, { passive: true });
  }

  /* ================= INTERACTIVE 3D FLIPBOOK RENDERER (XSS-SAFE DOM API) ================= */
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function buildPageNode(pageIdx) {
    const dict = I18N[state.lang];
    const cat = state.catalog;
    const wrap = el("div", "page-content");

    // Page 0: Cover
    if (pageIdx === 0) {
      const cov = el("div", "cover-page");
      const frame = el("div", "cover-frame");
      frame.appendChild(el("span", "cover-badge", dict.cover_edition));
      frame.appendChild(el("h3", "", dict.cover_title));
      frame.appendChild(el("p", "", dict.cover_sub));
      const thumbs = el("div", "cover-thumbs");
      [
        "assets/images/dish_baked_veggies_egg.png",
        "assets/images/dish_chickpea_avocado.png",
        "assets/images/dish_salmon_salad.png",
      ].forEach((src) => {
        const img = document.createElement("img");
        img.src = src;
        img.alt = "NutriLife dish";
        thumbs.appendChild(img);
      });
      frame.appendChild(thumbs);
      frame.appendChild(el("small", "", dict.cover_hint));
      cov.appendChild(frame);
      wrap.appendChild(cov);
      return wrap;
    }

    // Pages 1..21: Days
    if (pageIdx >= 1 && pageIdx <= 21) {
      const d = cat.days[pageIdx - 1];
      const loc = d[state.lang] || d.ru;

      const hdr = el("div", "day-header");
      hdr.appendChild(el("span", "day-num-pill", `${dict.day_prefix} ${d.day} / 21 • ${loc.tag}`));
      hdr.appendChild(el("span", "day-meta", `⏱ ${d.time}  •  🔥 ${d.kcal}`));
      wrap.appendChild(hdr);

      const img = document.createElement("img");
      img.className = "day-photo";
      img.src = d.photo;
      img.alt = loc.title;
      wrap.appendChild(img);

      wrap.appendChild(el("h3", "day-title", loc.title));
      wrap.appendChild(el("p", "day-summary", loc.summary));

      const ben = el("div", "day-benefit");
      const strong = el("strong", "", dict.benefit_label + " ");
      ben.appendChild(strong);
      ben.appendChild(document.createTextNode(loc.benefits));
      wrap.appendChild(ben);

      const canReadFull = state.unlocked || d.demo;
      if (canReadFull && loc.content) {
        wrap.appendChild(el("div", "day-recipe-box", loc.content));
      } else {
        const lock = el("div", "locked-recipe-box");
        lock.appendChild(el("h4", "", "🔒 " + dict.locked_title));
        lock.appendChild(el("p", "", dict.locked_desc));
        const cta = el("a", "btn btn-gold btn-sm js-buy-link", dict.locked_btn);
        cta.href = getBotUrl("book_day_" + d.day);
        cta.target = "_blank";
        cta.rel = "noopener noreferrer";
        lock.appendChild(cta);
        wrap.appendChild(lock);
      }
      return wrap;
    }

    // Page 22: Golden Rules
    if (pageIdx === 22) {
      wrap.appendChild(el("h3", "day-title", "✨ " + dict.rules_title));
      const ul = el("ul", "rules-list");
      const list = (cat.rules && (cat.rules[state.lang] || cat.rules.ru)) || [];
      list.forEach((ruleText, i) => {
        const li = el("li");
        li.appendChild(el("span", "rule-idx", String(i + 1)));
        li.appendChild(el("span", "", ruleText));
        ul.appendChild(li);
      });
      wrap.appendChild(ul);
      if (!state.unlocked) {
        const lock = el("div", "locked-recipe-box");
        lock.style.marginTop = "16px";
        lock.appendChild(el("p", "", "🔒 " + dict.rules_locked_note));
        const cta = el("a", "btn btn-gold btn-sm", dict.locked_btn);
        cta.href = getBotUrl("rules");
        cta.target = "_blank";
        cta.rel = "noopener noreferrer";
        lock.appendChild(cta);
        wrap.appendChild(lock);
      }
      return wrap;
    }

    // Page 23: Insulin Resistance GI Guide
    if (pageIdx === 23) {
      if (state.unlocked && cat.insulin_guide) {
        const gi = cat.insulin_guide[state.lang] || cat.insulin_guide.ru;
        wrap.appendChild(el("h3", "day-title", "🩺 " + gi.title));
        const grid = el("div", "gi-grid");

        const good = el("div", "gi-box gi-good");
        good.appendChild(el("h4", "", "✅ " + gi.allowed_title));
        const ulG = el("ul");
        gi.allowed.forEach((item) => ulG.appendChild(el("li", "", item)));
        good.appendChild(ulG);

        const bad = el("div", "gi-box gi-bad");
        bad.appendChild(el("h4", "", "🚫 " + gi.forbidden_title));
        const ulB = el("ul");
        gi.forbidden.forEach((item) => ulB.appendChild(el("li", "", item)));
        bad.appendChild(ulB);

        grid.appendChild(good);
        grid.appendChild(bad);
        wrap.appendChild(grid);
      } else {
        wrap.appendChild(el("h3", "day-title", "🩺 " + dict.gi_locked_title));
        const lock = el("div", "locked-recipe-box");
        lock.appendChild(el("h4", "", "🔒 " + dict.locked_title));
        lock.appendChild(el("p", "", dict.locked_desc));
        const cta = el("a", "btn btn-gold btn-sm", dict.locked_btn);
        cta.href = getBotUrl("gi_guide");
        cta.target = "_blank";
        cta.rel = "noopener noreferrer";
        lock.appendChild(cta);
        wrap.appendChild(lock);
      }
      return wrap;
    }

    // Page 24: Closing Inspirational Quote
    const q = cat.closing_quote[state.lang] || cat.closing_quote.ru;
    const qp = el("div", "quote-page");
    qp.appendChild(el("div", "quote-mark", "“"));
    qp.appendChild(el("p", "quote-text", q.quote));
    qp.appendChild(el("div", "quote-author", q.author));
    qp.appendChild(el("p", "quote-wishes", q.wishes));
    wrap.appendChild(qp);
    return wrap;
  }

  function updateBookNavUI() {
    const p = state.currentPage;
    document.getElementById("page-counter").textContent = `${p + 1} / ${state.totalPages}`;
    const pct = ((p + 1) / state.totalPages) * 100;
    document.getElementById("page-progress").style.width = `${pct}%`;

    document.querySelectorAll(".book-tab").forEach((t) => {
      const target = Number(t.getAttribute("data-jump"));
      let active = false;
      if (target === 0 && p === 0) active = true;
      else if (target === 1 && p >= 1 && p <= 7) active = true;
      else if (target === 8 && p >= 8 && p <= 14) active = true;
      else if (target === 15 && p >= 15 && p <= 21) active = true;
      else if (target === p) active = true;
      t.classList.toggle("active", active);
    });
  }

  function renderBookPage(newIndex, animate = true, direction = "next") {
    const clamped = Math.max(0, Math.min(state.totalPages - 1, newIndex));
    const activeEl = document.getElementById("book-page-active");
    const underEl = document.getElementById("book-page-under");
    if (!activeEl || !underEl || !state.catalog) return;

    if (!animate) {
      state.currentPage = clamped;
      activeEl.replaceChildren(buildPageNode(clamped));
      updateBookNavUI();
      return;
    }

    if (state.isFlipping || clamped === state.currentPage) return;
    state.isFlipping = true;
    underEl.replaceChildren(buildPageNode(clamped));
    underEl.style.opacity = "1";
    activeEl.classList.add(direction === "next" ? "flip-out-next" : "flip-out-prev");
    heroVeg?.boostSpin(direction === "next" ? 0.16 : -0.16);

    setTimeout(() => {
      state.currentPage = clamped;
      activeEl.classList.remove("flip-out-next", "flip-out-prev");
      activeEl.replaceChildren(buildPageNode(clamped));
      underEl.style.opacity = "0";
      state.isFlipping = false;
      updateBookNavUI();
    }, 340);
  }

  function setupBookControls() {
    const goNext = () => renderBookPage(state.currentPage + 1, true, "next");
    const goPrev = () => renderBookPage(state.currentPage - 1, true, "prev");

    document.getElementById("btn-next-page")?.addEventListener("click", goNext);
    document.getElementById("btn-prev-page")?.addEventListener("click", goPrev);
    document.getElementById("flip-next-corner")?.addEventListener("click", goNext);
    document.getElementById("flip-prev-corner")?.addEventListener("click", goPrev);

    document.querySelectorAll(".book-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = Number(btn.getAttribute("data-jump"));
        renderBookPage(target, true, target >= state.currentPage ? "next" : "prev");
      });
    });

    // Touch swipe left / right directly on book (strictly horizontal & never hijacks recipe reading/scroll!)
    const stage = document.getElementById("flipbook-stage");
    let sx = null;
    let sy = null;
    let swipeBlocked = false;
    stage?.addEventListener(
      "touchstart",
      (e) => {
        if (e.touches.length !== 1) {
          swipeBlocked = true;
          return;
        }
        // Never flip pages while the user is reading/scrolling inside the recipe text block
        swipeBlocked = Boolean(e.target.closest(".day-recipe-box, .rules-list, .gi-grid, a, button"));
        sx = e.touches[0].clientX;
        sy = e.touches[0].clientY;
      },
      { passive: true }
    );
    stage?.addEventListener(
      "touchend",
      (e) => {
        if (swipeBlocked || sx === null || sy === null || !e.changedTouches[0]) {
          sx = null;
          sy = null;
          swipeBlocked = false;
          return;
        }
        const dx = sx - e.changedTouches[0].clientX;
        const dy = sy - e.changedTouches[0].clientY;
        sx = null;
        sy = null;
        // Require a clear intentional horizontal swipe (>85px and at least 2.4x wider than vertical drift)
        if (Math.abs(dx) > 85 && Math.abs(dx) > Math.abs(dy) * 2.4) {
          if (dx > 0) goNext();
          else goPrev();
        }
      },
      { passive: true }
    );
  }

  /* ================= SOUND CATEGORIES SHOWCASE ================= */
  function renderSoundSection() {
    if (!state.catalog?.audio) return;
    const dict = I18N[state.lang];
    const catsWrap = document.getElementById("sound-cat-tabs");
    const grid = document.getElementById("sound-tracks-grid");
    if (!catsWrap || !grid) return;

    catsWrap.replaceChildren();
    state.catalog.audio.categories.forEach((c) => {
      const loc = c[state.lang] || c.ru;
      const btn = el("button", "sound-cat-btn" + (c.id === state.activeSoundCat ? " active" : ""), `${c.icon} ${loc.name}`);
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.activeSoundCat = c.id;
        renderSoundSection();
      });
      catsWrap.appendChild(btn);
    });

    grid.replaceChildren();
    const tracks = state.catalog.audio.tracks.filter((t) => t.category === state.activeSoundCat);
    tracks.forEach((tr) => {
      const loc = tr[state.lang] || tr.ru;
      const card = el("article", "track-card");
      const top = el("div", "track-top");
      top.appendChild(el("span", "track-dur", `⏱ ${tr.duration}${tr.loop ? " • Loop" : ""}`));
      const waves = el("div", "wave-bars");
      for (let i = 0; i < 4; i++) waves.appendChild(el("i"));
      top.appendChild(waves);
      card.appendChild(top);
      card.appendChild(el("h3", "", loc.title));
      card.appendChild(el("p", "", loc.effect));
      card.appendChild(el("div", "track-best", `${dict.best_for_label} ${loc.best_for}`));
      grid.appendChild(card);
    });
  }

  /* ================= LIVE AI CHAT (XSS-SAFE) ================= */
  function appendMsg(role, text) {
    const box = document.getElementById("ai-messages");
    if (!box) return;
    const node = el("div", "msg " + (role === "user" ? "msg-user" : "msg-bot"), text);
    box.appendChild(node);
    box.scrollTop = box.scrollHeight;
  }

  function renderAiChips() {
    const wrap = document.getElementById("ai-chips");
    if (!wrap) return;
    wrap.replaceChildren();
    I18N[state.lang].ai_chips.forEach((q) => {
      const btn = el("button", "ai-chip", q);
      btn.type = "button";
      btn.addEventListener("click", () => sendAiQuestion(q));
      wrap.appendChild(btn);
    });
  }

  async function sendAiQuestion(text) {
    const clean = text.trim();
    if (clean.length < 2) return;
    appendMsg("user", clean);
    const input = document.getElementById("ai-input");
    if (input) input.value = "";

    const thinkingNode = el("div", "msg msg-bot", "...");
    const box = document.getElementById("ai-messages");
    box.appendChild(thinkingNode);
    box.scrollTop = box.scrollHeight;

    try {
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: clean,
          lang: state.lang,
          token: state.token || "",
        }),
      });
      const data = await resp.json();
      thinkingNode.textContent = data.reply || data.error || "Попробуйте ещё раз чуть позже.";
    } catch {
      // Static local preview fallback if opened without serverless API running
      thinkingNode.textContent =
        state.lang === "kz"
          ? "NutriLife ИИ: 21 күндік мәзірде тек Гхи майы, 10 000 қадам, 22:00-де ұйықтау және 10 медитациялық дыбыс біріктірілген. Толық ИИ-көмекші Telegram-ботта 24/7 қолжетімді!"
          : "NutriLife ИИ: В программе 21 дня — готовка на масле Гхи, 10 000 шагов, сон в 22:00 с нашим 9-минутным треком и мягкий переход на ИГ 16/8. Полный ИИ-помощник доступен 24/7 в Telegram-боте!";
    }
    box.scrollTop = box.scrollHeight;
  }

  function setupAiForm() {
    appendMsg("bot", I18N[state.lang].ai_welcome);
    document.getElementById("ai-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = document.getElementById("ai-input");
      if (input) sendAiQuestion(input.value);
    });
  }

  /* ================= BOOTSTRAP ================= */
  let heroVeg = null;

  async function init() {
    const params = new URLSearchParams(window.location.search);
    const urlLang = params.get("lang");
    if (urlLang === "kz" || urlLang === "ru") state.lang = urlLang;

    const mode = params.get("mode");
    const token = params.get("token") || "";
    if (mode === "app") {
      document.body.classList.add("app-mode");
      window.Telegram?.WebApp?.ready?.();
      window.Telegram?.WebApp?.expand?.();
    }

    // Load catalog: try secure unlocked endpoint if token provided, else public preview catalog
    if (token) {
      state.token = token;
      try {
        const res = await fetch(`/api/book?token=${encodeURIComponent(token)}`);
        if (res.ok) {
          const full = await res.json();
          if (full.unlocked) {
            state.unlocked = true;
            state.catalog = full;
            document.getElementById("app-unlocked-banner")?.classList.remove("hidden");
          }
        }
      } catch {
        // Fallback to public preview
      }
    }

    if (!state.catalog) {
      const res = await fetch("data/public_catalog.json");
      state.catalog = await res.json();
    }

    document.querySelectorAll(".lang-btn, .lang-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.lang = btn.getAttribute("data-lang") === "kz" ? "kz" : "ru";
        applyI18n();
      });
    });

    setupSplash();
    setupBookControls();
    setupAiForm();
    applyI18n();

    // Initialize interactive 3D avocados after Three.js loads
    window.addEventListener("load", () => {
      if (window.NutriLife3D) {
        if (!document.body.classList.contains("app-mode")) {
          window.NutriLife3D.init3DVegetable("splash-veg-canvas", { initialRotY: 0.35 });
          heroVeg = window.NutriLife3D.init3DVegetable("hero-veg-canvas", { initialRotY: -0.25 });
        }
      }
    });
  }

  init();
})();
