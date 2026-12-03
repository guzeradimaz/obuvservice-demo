/* Brand data for the direct-automation emulator (insta/index.html).
   ОбувьСервис: shoe repair and tailoring. "Services" are repair types, "classes" are shoe types.
   Prices are the lowest "from" price per shoe type, taken from ../data/prices.json (demo values). */
window.BRAND = {
  name: 'ОбувьСервис',
  handle: 'obuv_service.minsk',
  initials: 'ОС',
  category: 'Ремонт и пошив обуви',
  city: 'Центр',
  address: 'Минск, ул. Берестянская 4',
  phone: '+375 29 914-27-73',
  phoneTel: '+375299142773',
  rating: '★ 5,0 в Яндексе · 4,6 в Google',
  // working hours are unknown: open:0/close:24 keeps the emulator out of "night" mode
  hours: { text: 'часы уточняются', open: 0, close: 24 },
  masters: ['мастер'],
  masterOnDuty: 'Мастер',
  currency: 'BYN',
  priceNote: 'Цены примерные, «от». Точнее по фото.',

  links: {
    booking: '../site/#prices',
    bot: '../bot/',
    back: '../'
  },

  classes: [
    { t: 'Туфли', short: 'Туфли', keys: ['туфл', 'лодочк', 'босонож', 'балетк'] },
    { t: 'Ботинки и сапоги', short: 'Ботинки', keys: ['ботин', 'сапог', 'сапож', 'челси', 'берц'] },
    { t: 'Кроссовки', short: 'Кроссовки', keys: ['кроссов', 'кед', 'сникер'] }
  ],

  services: [
    { id: 'guard', name: 'Профилактика подошвы', short: 'Профилактика', keys: ['профилакт'], p: [30, 30, 25], dur: '1 день' },
    { id: 'glue', name: 'Подклейка подошвы', short: 'Подклейка', keys: ['подклей', 'отклеил', 'отходит подошв', 'клей'], p: [15, 15, 15], dur: '1 день' },
    { id: 'sole', name: 'Замена подошвы', short: 'Подошва', keys: ['подошв'], p: [70, 70, 60], dur: '3-5 дней' },
    { id: 'stitch', name: 'Прошивка', short: 'Прошивка', keys: ['прошив', 'шов', 'порвал', 'распорол'], p: [15, 15, 15], dur: '1 день' },
    { id: 'stretch', name: 'Растяжка', short: 'Растяжка', keys: ['растян', 'растяж', 'жмут', 'малы', 'давят'], p: [15, 15, 15], dur: '1 день' },
    { id: 'paint', name: 'Покраска, обновление цвета', short: 'Покраска', keys: ['покрас', 'перекрас', 'цвет', 'потерт', 'облез'], p: [25, 25, 30], dur: '2-3 дня' },
    { id: 'counter', name: 'Ремонт задника', short: 'Задник', keys: ['задник', 'пятк', 'заплат'], p: [20, 20, 20], dur: '1-2 дня' }
  ],

  // drop-off slots for "записаться" (hours unknown: daytime only)
  times: ['10:00', '11:00', '12:30', '14:00', '15:30', '17:00'],

  quick: ['Сколько стоит поменять набойки?', 'Можно оценить по фото?', 'Где вы находитесь?', 'Готова моя обувь?'],

  // extra intents, checked before the built-in ones
  intents: [
    { keys: ['набойк'],
      html: '<p>Набойки на женском каблуке от 10 BYN, металлокерамика от 18, мужские от 20.</p><p>15-20 минут, при вас.</p>',
      buttons: [{ t: 'Оценить по фото в Telegram', href: '../bot/', ext: true }] },
    { keys: ['по фото', 'оцени', 'оценк', 'посмотрите', 'скину фото', 'пришлю фото'],
      html: '<p>Да! Пришлите 1-3 фото сюда, мастер назовёт цену.</p><p>В Telegram-боте вилка цены видна сразу.</p>',
      buttons: [{ t: 'Оценить в Telegram-боте', href: '../bot/', ext: true }, { t: 'Прайс на сайте', href: '../site/#prices', ext: true }] },
    { keys: ['готов', 'статус', 'забирать', 'забрать', 'моя обувь', 'мой заказ'],
      html: '<p>Статус - по номеру с квитанции.</p><p>«Готово, можно забирать» Telegram-бот пришлёт сам.</p>',
      buttons: [{ t: 'Статус в Telegram-боте', href: '../bot/', ext: true }] },
    { keys: ['каблук'],
      html: '<p>Каблук: закрепить от 15 BYN, обтяжка кожей от 25, замена от 45.</p><p>Точнее по фото.</p>',
      buttons: [{ t: 'Оценить по фото в Telegram', href: '../bot/', ext: true }] },
    { keys: ['молни', 'замок', 'бегун'],
      html: '<p>Молния: бегунок от 10 BYN, на ботинках от 30, на сапогах от 40.</p><p>1-2 дня.</p>',
      buttons: [{ t: 'Оценить по фото в Telegram', href: '../bot/', ext: true }] },
    { keys: ['сумк', 'кошел', 'ремень', 'рюкзак'],
      html: '<p>Сумки: молния от 30 BYN, ручки от 25, покраска от 50.</p><p>Пришлите фото, назовём точнее.</p>',
      buttons: [{ t: 'Оценить по фото в Telegram', href: '../bot/', ext: true }] },
    { keys: ['пошив', 'сшить', 'пошить', 'по мерке'],
      html: '<p>Пошив обуви по мерке - от 250 BYN, срок по договорённости.</p><p>Детали обсудит мастер.</p>',
      buttons: [{ t: 'Позвонить', href: 'tel:+375299142773' }] }
  ],

  text: {
    priceAll: 'Цены «от» по типу обуви 👇',
    priceDepends: ', точнее по фото',
    priceBook: 'Пришлите фото - назовём точную цену.',
    hoursWho: 'Часы работы: ',
    photosChip: 'До и после',
    photosIntro: 'До и после 👇',
    photosOutro: 'Иллюстрации, не фото реальных работ.',
    bookAsk: 'Что нужно сделать?',
    clsAsk: 'Какая обувь?',
    clsLabel: 'Обувь',
    btnSite: 'Прайс на сайте',
    btnBot: 'Статус в Telegram-боте',
    afterBook: 'Статус и «Готово» - в Telegram-боте.',
    commentAsk: 'Какая обувь? Подскажу цену.',
    leadsTitle: 'Вопросов за вечер',
    onDuty: 'мастер ответит в рабочее время',
    confirmHello: ', здравствуйте!',
    pricePrefix: 'от ',
    clsLower: true,
    asideH1: 'Спросили цену - ответ за 3 секунды',
    asideLead: 'Цена, адрес и статус без мастера.',
    asideList: '<li><b>Цена</b> из прайса сразу</li><li><b>Оценка по фото</b> в Telegram</li><li><b>Вопрос</b> сразу у мастера</li>',
    asideHint: 'Нажмите «Смотреть сценарий». Демо, цены примерные.'
  },

  works: [
    { src: '../img/heel-broken.svg', tag: 'ДО', cap: 'Сломан каблук (иллюстрация)' },
    { src: '../img/heel-fixed.svg', tag: 'ПОСЛЕ', cap: 'Каблук заменён (иллюстрация)' },
    { src: '../img/sole-worn.svg', tag: 'ДО', cap: 'Стёрта подошва (иллюстрация)' },
    { src: '../img/sole-new.svg', tag: 'ПОСЛЕ', cap: 'Новая подошва (иллюстрация)' }
  ],

  story: {
    img: '../img/workshop.jpg',
    text: 'Ремонт и пошив обуви в центре Минска',
    service: 'guard',
    reply: 'А профилактику на ботинки сколько?',
    cls: 1
  },

  post: {
    img: '../img/hero.jpg',
    caption: 'Все виды ремонта и пошив обуви в центре Минска. Цену по фото - в директ.',
    likes: 38,
    comments: [{ u: 'demo.client', t: 'А сапоги с молнией берёте?' }],
    comment: 'цена?',
    service: 'sole'
  },

  demo: {
    start: '21:47',
    client: { name: 'Марина', handle: 'marina.demo', initials: 'М', phone: '+375 29 000-00-01' }
  },

  // demo leads (invented, for the master tab)
  leads: [
    { name: 'Анна (демо)', handle: 'anna.demo', initials: 'А', src: 'direct', time: '21:12', svc: 'counter', cls: 0, day: 1, at: '11:00',
      phone: '+375 29 000-00-02', status: 'new', quote: 'Натёрся задник на туфлях, можно заплатку?' },
    { name: 'Ольга (демо)', handle: 'olga.demo', initials: 'О', src: 'comment', time: '20:16', svc: 'sole', cls: 1,
      status: 'new', quote: 'цена?', note: 'Получила цены в директ, пока без визита' },
    { name: 'Сергей (демо)', handle: 'serg.demo', initials: 'С', src: 'story', time: '19:34', svc: 'guard', cls: 1, day: 2, at: '12:30',
      phone: '+375 44 000-00-03', status: 'ok', quote: 'Профилактику на зимние ботинки сделаете?' },
    { name: 'Юля (демо)', handle: 'julia.demo', initials: 'Ю', src: 'direct', time: '19:08', svc: 'stretch', cls: 0, day: 1, at: '14:00',
      phone: '+375 33 000-00-04', status: 'no', quote: 'Туфли жмут, растянете к пятнице?', note: 'Клиентка принесла сама, без записи' }
  ]
};
