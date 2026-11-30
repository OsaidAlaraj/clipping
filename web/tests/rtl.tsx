// Every test renders under the same Mantine provider the app uses. Tests keep importing "@testing-library/react"; vitest points that here.
import { MantineProvider } from "@mantine/core";
import * as real from "@testing-library/react/pure";

import { theme } from "@/lib/theme";

const Wrapper = ({ children }: { children: React.ReactNode }) => <MantineProvider theme={theme} env="test" withCssVariables={false} withGlobalClasses={false}>{children}</MantineProvider>;

export * from "@testing-library/react/pure";
export const render = ((ui: any, options: any) => real.render(ui, { wrapper: Wrapper, ...options })) as typeof real.render;
export const renderHook = ((hook: any, options: any) => real.renderHook(hook, { wrapper: Wrapper, ...options })) as typeof real.renderHook;
