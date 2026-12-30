import { AlphaDeskWorkspace } from "@/app/page";
import type { DeskKind } from "@/lib/types";

const VALID_DESKS: DeskKind[] = ["watchlist", "veloflow", "replay", "backtest", "builder", "screener", "macro", "scanner", "journal", "consultant"];

export default async function DeskRoutePage({ params }: { params: Promise<{ tab: string }> }) {
  const { tab } = await params;
  const normalized = tab.toLowerCase() as DeskKind;
  const kind: DeskKind = VALID_DESKS.includes(normalized) ? normalized : "watchlist";
  return <AlphaDeskWorkspace initialKind={kind} />;
}
