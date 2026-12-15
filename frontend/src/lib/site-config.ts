/** Общие настройки сайта: название и пункты навигации. */
export const siteConfig = {
  name: "LoadLab",
  tagline: "Платформа для обучения нагрузочному тестированию",
  learnHref: "/learn",
  nav: [
    { label: "О проекте", href: "/#about" },
    { label: "Курс", href: "/#course" },
    { label: "Почему мы", href: "/#advantages" },
    { label: "Программа", href: "/learn" },
    { label: "Поиск", href: "/search" },
    { label: "Тренажёры", href: "/trainers" },
    { label: "Разборы", href: "/interviews" },
    { label: "Экзамен", href: "/exams" },
    { label: "Собеседование", href: "/mock-interview" },
  ],
  desktopNav: [
    { label: "Программа", href: "/learn" },
    { label: "Поиск", href: "/search" },
    { label: "Тренажёры", href: "/trainers" },
    { label: "Экзамен", href: "/exams" },
  ],
  moreNav: [
    { label: "Собеседования", href: "/interviews" },
    { label: "Словарь", href: "/glossary" },
    { label: "JMeter-симулятор", href: "/jmeter-simulator" },
    { label: "Финальный проект", href: "/final-project" },
    { label: "О курсе", href: "/#about" },
  ],
} as const;
