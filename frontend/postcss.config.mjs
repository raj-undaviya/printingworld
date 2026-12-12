// Use Tailwind's ESM entry so older Node runtimes never require() magic-string.
export default async function postcssConfig() {
  const { default: tailwindcss } = await import(
    /* turbopackIgnore: true */ "@tailwindcss/postcss"
  );
  return { plugins: [tailwindcss()] };
}
