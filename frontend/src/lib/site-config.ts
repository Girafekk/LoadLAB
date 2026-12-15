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
    { label: "Тренажёры", href: "/trainers" },
    { label: "Разборы", href: "/interviews" },
    { label: "Экзамен", href: "/exams" },
    { label: "Собеседование", href: "/mock-interview" },
  ],
} as const;
