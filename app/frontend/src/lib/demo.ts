export const isDemo = import.meta.env.VITE_DEMO_MODE === 'true';
export const appTitle = isDemo ? '(Demo) lil-subtracker' : 'lil-subtracker';
