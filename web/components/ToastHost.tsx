"use client";

import { Button, Notification } from "@mantine/core";

import { useLang } from "@/lib/i18n";
import { dismissToast, useToast } from "@/lib/toast";

/** The one floating message (with Undo when an action has one), drawn with Mantine's Notification. Fixed in place, so it never moves the page.
 *  The store in lib/toast.ts keeps the timer, so a new message replaces the old one and every screen keeps calling showToast(). */
export default function ToastHost() {
  const toast = useToast();
  const { rtl, tr } = useLang();
  if (!toast) return null;
  const { action } = toast;
  const error = toast.tone === "error";
  return (
    <div className="toast-host" style={{ position: "fixed", bottom: "calc(var(--nav-h, 64px) + 34px + env(safe-area-inset-bottom))", insetInline: 16, zIndex: 400, display: "flex", justifyContent: rtl ? "flex-start" : "flex-end", pointerEvents: "none" }}>
      <Notification key={toast.id} role={error ? "alert" : "status"} withBorder radius="lg" color={error ? "red" : "ink"} withCloseButton={!action} closeButtonProps={{ "aria-label": tr("Dismiss", "إغلاق") }}
        onClose={dismissToast} style={{ pointerEvents: "auto", maxWidth: 420, width: "100%", boxShadow: "0 10px 30px rgba(14,14,16,0.18)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, justifyContent: "space-between" }}>
          <span className="msg">{toast.message}</span>
          {action && <Button size="compact-md" variant="filled" onClick={() => { dismissToast(); action.run(); }}>{action.label}</Button>}
        </div>
      </Notification>
    </div>
  );
}
