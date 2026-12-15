import Link from "next/link";

import { AuthMenu } from "@/components/layout/auth-menu";
import { Logo } from "@/components/layout/logo";
import { MobileNav } from "@/components/layout/mobile-nav";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { buttonVariants } from "@/components/ui/button";
import { siteConfig } from "@/lib/site-config";
import { cn } from "@/lib/utils";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b bg-background/85 backdrop-blur">
      <div className="relative mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        <Logo />

        <nav aria-label="Основная навигация" className="hidden min-[1024px]:block">
          <ul className="flex items-center gap-1">
            {siteConfig.desktopNav.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="rounded-md px-2 py-2 text-sm font-medium whitespace-nowrap text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                >
                  {item.label}
                </Link>
              </li>
            ))}
            <li>
              <details className="group relative">
                <summary className="cursor-pointer list-none rounded-md px-2 py-2 text-sm font-medium text-muted-foreground hover:bg-muted hover:text-foreground">
                  Ещё ▾
                </summary>
                <div className="absolute right-0 top-full z-50 min-w-56 rounded-xl border bg-card p-2 shadow-xl">
                  {siteConfig.moreNav.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      className="block rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
                    >
                      {item.label}
                    </Link>
                  ))}
                </div>
              </details>
            </li>
          </ul>
        </nav>

        <div className="flex items-center gap-1">
          <ThemeToggle />
          <div className="hidden sm:block">
            <AuthMenu />
          </div>
          <Link
            href={siteConfig.learnHref}
            className={cn(buttonVariants({ size: "lg" }), "hidden px-4 lg:inline-flex xl:hidden")}
          >
            Начать обучение
          </Link>
          <MobileNav />
        </div>
      </div>
    </header>
  );
}
