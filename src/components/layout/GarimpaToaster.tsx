"use client";
// Toasts do site na paleta do Garimpa (areia, preto e mostarda).
import React from "react";
import { Toaster } from "sonner";

export function GarimpaToaster() {
  return (
    <Toaster
      position="bottom-center"
      richColors
      closeButton
      style={
        {
          "--normal-bg": "var(--bg-sand-50)",
          "--normal-border": "var(--bg-sand-300)",
          "--normal-text": "var(--text-dark)",
          "--success-bg": "var(--cat-transport-bg)",
          "--success-border": "var(--cat-transport-border)",
          "--success-text": "var(--cat-transport-text)",
          "--info-bg": "var(--cat-flight-bg)",
          "--info-border": "var(--cat-flight-border)",
          "--info-text": "var(--cat-flight-text)",
          "--warning-bg": "var(--brand-yellow-soft)",
          "--warning-border": "var(--brand-yellow)",
          "--warning-text": "var(--text-dark)",
          "--error-bg": "var(--cat-food-bg)",
          "--error-border": "var(--cat-food-border)",
          "--error-text": "var(--cat-food-text)",
        } as React.CSSProperties
      }
    />
  );
}
