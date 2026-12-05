# ADR 001: Web Components for the micro-frontends

## Context

Three UI areas change at different speeds, and the build should not force one framework on all of them. The app is self-hosted by readers, so a large runtime download is a real cost.

## Decision

Build the shell and each micro-frontend with Lit and TypeScript, compile each one separately with Vite into a single ES module, and mount them as custom elements. Shared styling lives in SCSS tokens that the shell publishes as CSS custom properties.

## Consequence

Each micro-frontend builds, tests and mounts on its own, and the browser keeps a small runtime. The trade-off is that cross-component state has to move through DOM events rather than a shared store, and shadow DOM means styles must go through custom properties instead of global classes.
