import type { ReactNode, SVGProps } from "react";

type IconName = "alert" | "arrowRight" | "audio" | "bell" | "book" | "calendar" | "check" | "checkCircle" | "chevronRight" | "document" | "group" | "help" | "home" | "info" | "microphone" | "play" | "resource" | "signOut" | "upload" | "user";

interface IconProps extends SVGProps<SVGSVGElement> { name: IconName; }

const paths: Record<IconName, ReactNode> = {
  alert: <><circle cx="12" cy="12" r="9" /><path d="M12 7v6" /><path d="M12 16.5h.01" /></>,
  arrowRight: <path d="M5 12h14m-6-6 6 6-6 6" />,
  audio: <><path d="M12 4v16" /><path d="M8 8v8" /><path d="M16 7v10" /><path d="M4 10v4" /><path d="M20 10v4" /></>,
  bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>,
  book: <><path d="M4 5a3 3 0 0 1 3-3h5v18H7a3 3 0 0 0-3 2V5Z" /><path d="M20 5a3 3 0 0 0-3-3h-5v18h5a3 3 0 0 1 3 2V5Z" /></>,
  calendar: <><rect height="15" rx="2" width="16" x="4" y="5" /><path d="M8 3v4m8-4v4M4 10h16" /></>,
  check: <path d="m5 12 4 4L19 6" />,
  checkCircle: <><circle cx="12" cy="12" r="9" /><path d="m8 12 2.5 2.5L16 9" /></>,
  chevronRight: <path d="m9 5 7 7-7 7" />,
  document: <><path d="M7 3h7l3 3v15H7z" /><path d="M14 3v4h4" /><path d="M10 12h5M10 16h5" /></>,
  group: <><circle cx="8" cy="9" r="3" /><circle cx="17" cy="10" r="2" /><path d="M3 20v-2a5 5 0 0 1 10 0v2m1-2a4 4 0 0 1 7 0v2" /></>,
  help: <><circle cx="12" cy="12" r="9" /><path d="M9.5 9a2.7 2.7 0 1 1 4.6 1.9c-1.4 1.2-2.1 1.7-2.1 3.1" /><path d="M12 17h.01" /></>,
  home: <><path d="m3 11 9-8 9 8" /><path d="M5 10v10h14V10" /><path d="M10 20v-6h4v6" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5" /><path d="M12 8h.01" /></>,
  microphone: <><path d="M12 3v11m0 4v3m-5-8a5 5 0 0 0 10 0V8a5 5 0 0 0-10 0v5Z" /></>,
  play: <><circle cx="12" cy="12" r="9" /><path d="m10 8 6 4-6 4Z" /></>,
  resource: <><path d="M5 4h14v16H5z" /><path d="M8 8h8M8 12h8M8 16h5" /></>,
  signOut: <><path d="M14 5h5v14h-5" /><path d="m11 8-4 4 4 4m-4-4h10" /></>,
  upload: <><path d="M12 16V4" /><path d="m8 8 4-4 4 4" /><path d="M5 14v6h14v-6" /></>,
  user: <><circle cx="12" cy="8" r="3" /><path d="M5 21c.7-4 3.1-6 7-6s6.3 2 7 6" /></>
};

export function Icon({ name, ...props }: IconProps) {
  return <svg aria-hidden="true" fill="none" height="1em" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" viewBox="0 0 24 24" width="1em" {...props}>{paths[name]}</svg>;
}
