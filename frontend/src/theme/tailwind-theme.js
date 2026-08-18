/** Merge this object into the project's Tailwind theme.extend configuration. */
export const chatPinTheme = {
  colors: {
    cp: {
      bg: '#0B0D14', surface: '#131722', raised: '#1B2030', border: '#2B3245',
      text: '#F8FAFC', muted: '#A8B0C2', primary: '#7C3AED', violet: '#A855F7',
      accent: '#FBBF24', success: '#22C55E', warning: '#F59E0B', danger: '#EF4444', info: '#38BDF8'
    }
  },
  fontFamily: { sans: ['Inter', 'ui-sans-serif', 'system-ui'], mono: ['JetBrains Mono', 'ui-monospace'] },
  borderRadius: { 'cp-sm': '6px', 'cp': '10px', 'cp-lg': '16px', 'cp-xl': '22px' },
  boxShadow: { 'cp-sm': '0 2px 8px rgb(0 0 0 / 24%)', 'cp': '0 12px 32px rgb(0 0 0 / 32%)' }
};
