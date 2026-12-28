"use client";

import { getApps, initializeApp, type FirebaseApp } from "firebase/app";
import {
  GoogleAuthProvider,
  getAuth,
  onAuthStateChanged,
  signInWithPopup,
  signOut,
  type Auth,
  type User,
} from "firebase/auth";
import {
  collection,
  deleteDoc,
  doc,
  getDoc,
  getDocs,
  getFirestore,
  setDoc,
  type Firestore,
} from "firebase/firestore";
import firebaseConfig from "../../firebase-applet-config.json";

let appInstance: FirebaseApp | null = null;
let authInstance: Auth | null = null;
let dbInstance: Firestore | null = null;

export function getFirebaseClient(): { app: FirebaseApp; auth: Auth; db: Firestore } {
  if (!appInstance) {
    appInstance = getApps().length > 0 ? getApps()[0] : initializeApp(firebaseConfig);
    authInstance = getAuth(appInstance);
    dbInstance = getFirestore(appInstance, firebaseConfig.firestoreDatabaseId);
  }
  return { app: appInstance, auth: authInstance!, db: dbInstance! };
}

export enum OperationType {
  CREATE = "create",
  UPDATE = "update",
  DELETE = "delete",
  LIST = "list",
  GET = "get",
  WRITE = "write",
}

export interface FirestoreErrorInfo {
  error: string;
  operationType: OperationType;
  path: string | null;
  authInfo: {
    userId?: string | null;
    email?: string | null;
    emailVerified?: boolean | null;
    isAnonymous?: boolean | null;
    tenantId?: string | null;
    providerInfo?: { providerId?: string | null; email?: string | null }[];
  };
}

export function handleFirestoreError(
  error: unknown,
  operationType: OperationType,
  path: string | null
): never {
  const { auth } = getFirebaseClient();
  const u = auth.currentUser;
  const errInfo: FirestoreErrorInfo = {
    error: error instanceof Error ? error.message : String(error),
    operationType,
    path,
    authInfo: {
      userId: u?.uid,
      email: u?.email,
      emailVerified: u?.emailVerified,
      isAnonymous: u?.isAnonymous,
      tenantId: u?.tenantId,
      providerInfo: u?.providerData?.map((p) => ({ providerId: p.providerId, email: p.email })) || [],
    },
  };
  console.error("Firestore Error: ", JSON.stringify(errInfo));
  throw new Error(JSON.stringify(errInfo));
}

export async function signInWithGooglePopup(): Promise<{ user: User | null; fallbackUrl?: string; error?: string }> {
  if (typeof window !== "undefined") {
    const standaloneUrl = new URL(window.location.href);
    if (standaloneUrl.hostname === "127.0.0.1") {
      standaloneUrl.hostname = "localhost";
      window.location.replace(standaloneUrl.toString());
      return { user: null };
    }
    const { auth } = getFirebaseClient();
    try {
      const res = await signInWithPopup(auth, new GoogleAuthProvider());
      return { user: res.user };
    } catch (err: unknown) {
      const code = (err as { code?: string })?.code || "";
      if (
        window.self !== window.top ||
        code === "auth/popup-blocked" ||
        code === "auth/popup-closed-by-user" ||
        code === "auth/cancelled-popup-request" ||
        code === "auth/unauthorized-domain"
      ) {
        return {
          user: null,
          fallbackUrl: standaloneUrl.toString(),
          error: code || (err instanceof Error ? err.message : "Popup blocked"),
        };
      }
      return { user: null, error: err instanceof Error ? err.message : "Sign-in failed" };
    }
  }
  return { user: null };
}

export async function signOutFirebase(): Promise<void> {
  const { auth } = getFirebaseClient();
  await signOut(auth);
}

export function subscribeAuth(cb: (user: User | null) => void): () => void {
  const { auth } = getFirebaseClient();
  return onAuthStateChanged(auth, cb);
}

export async function saveUserProfileCloud(
  user: User,
  payload: {
    tradingStyle: "SCALP" | "INTRADAY" | "SWING";
    accountEquityUsd: number;
    riskPerTradePct: number;
    theme: "obsidian-silver" | "obsidian-gold";
  }
): Promise<void> {
  const { db } = getFirebaseClient();
  const path = `users/${user.uid}`;
  const userRef = doc(db, "users", user.uid);
  const now = new Date().toISOString();
  try {
    const existing = await getDoc(userRef);
    const baseData: Record<string, string | number> = {
      uid: user.uid,
      displayName: (user.displayName || "AlphaDesk Trader").slice(0, 120),
      email: (user.email || "").slice(0, 320),
      tradingStyle: payload.tradingStyle,
      accountEquityUsd: payload.accountEquityUsd,
      riskPerTradePct: payload.riskPerTradePct,
      theme: payload.theme,
      updatedAt: now,
    };
    if (!existing.exists()) {
      baseData.createdAt = now;
    }
    await setDoc(userRef, baseData, { merge: true });
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

export async function syncWatchlistItemCloud(
  user: User,
  item: { symbol: string; groupName: string; notes?: string }
): Promise<void> {
  const { db } = getFirebaseClient();
  const sym = item.symbol.toUpperCase().slice(0, 20);
  const path = `users/${user.uid}/watchlist/${sym}`;
  try {
    await setDoc(doc(db, "users", user.uid, "watchlist", sym), {
      uid: user.uid,
      symbol: sym,
      groupName: (item.groupName || "Core Majors").slice(0, 60),
      notes: (item.notes || "").slice(0, 500),
      updatedAt: new Date().toISOString(),
    });
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

export async function deleteWatchlistItemCloud(user: User, symbol: string): Promise<void> {
  const { db } = getFirebaseClient();
  const sym = symbol.toUpperCase().slice(0, 20);
  const path = `users/${user.uid}/watchlist/${sym}`;
  try {
    await deleteDoc(doc(db, "users", user.uid, "watchlist", sym));
  } catch (err) {
    handleFirestoreError(err, OperationType.DELETE, path);
  }
}

export async function syncJournalEntryCloud(
  user: User,
  entry: {
    alertId: string;
    symbol: string;
    direction: "LONG" | "SHORT";
    entryPrice: number;
    stopLoss: number;
    status: string;
    skipReason?: string | null;
    shadowOutcomeR?: number | null;
    actualR?: number | null;
    notes?: string;
  }
): Promise<void> {
  const { db } = getFirebaseClient();
  const aid = entry.alertId.slice(0, 64);
  const path = `users/${user.uid}/journal/${aid}`;
  const docData: Record<string, string | number> = {
    uid: user.uid,
    alertId: aid,
    symbol: entry.symbol.toUpperCase().slice(0, 20),
    direction: entry.direction,
    entryPrice: entry.entryPrice,
    stopLoss: entry.stopLoss,
    status: entry.status,
    notes: (entry.notes || "").slice(0, 1000),
    updatedAt: new Date().toISOString(),
  };
  if (entry.skipReason) docData.skipReason = entry.skipReason.slice(0, 40);
  if (typeof entry.shadowOutcomeR === "number") docData.shadowOutcomeR = entry.shadowOutcomeR;
  if (typeof entry.actualR === "number") docData.actualR = entry.actualR;
  try {
    await setDoc(doc(db, "users", user.uid, "journal", aid), docData, { merge: true });
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

export async function syncVaultStrategyCloud(
  user: User,
  spec: {
    strategy_id: string;
    name: string;
    direction: "LONG" | "SHORT" | "BOTH";
    execution_timeframe: string;
    vault_meta?: {
      active_in_radar?: boolean;
      verified_ev_r?: number | null;
      verified_grade?: string | null;
    };
  }
): Promise<void> {
  const { db } = getFirebaseClient();
  const sid = spec.strategy_id.slice(0, 80);
  const path = `users/${user.uid}/strategies/${sid}`;
  const docData: Record<string, string | number | boolean> = {
    uid: user.uid,
    strategyId: sid,
    name: (spec.name || "AlphaDesk Strategy").slice(0, 160),
    direction: spec.direction,
    executionTimeframe: spec.execution_timeframe,
    activeInRadar: Boolean(spec.vault_meta?.active_in_radar),
    specJson: JSON.stringify(spec).slice(0, 24000),
    updatedAt: new Date().toISOString(),
  };
  if (typeof spec.vault_meta?.verified_ev_r === "number") {
    docData.verifiedEvR = Math.max(-50, Math.min(50, spec.vault_meta.verified_ev_r));
  }
  if (
    spec.vault_meta?.verified_grade &&
    ["A+", "A", "B", "C", "D", "F"].includes(spec.vault_meta.verified_grade)
  ) {
    docData.verifiedGrade = spec.vault_meta.verified_grade;
  }
  try {
    await setDoc(doc(db, "users", user.uid, "strategies", sid), docData, { merge: true });
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

export async function deleteVaultStrategyCloud(user: User, strategyId: string): Promise<void> {
  const { db } = getFirebaseClient();
  const sid = strategyId.slice(0, 80);
  const path = `users/${user.uid}/strategies/${sid}`;
  try {
    await deleteDoc(doc(db, "users", user.uid, "strategies", sid));
  } catch (err) {
    handleFirestoreError(err, OperationType.DELETE, path);
  }
}

export async function fetchUserCloudSnapshot(user: User): Promise<{
  watchlistCount: number;
  journalCount: number;
  strategiesCount: number;
}> {
  const { db } = getFirebaseClient();
  try {
    const [wSnap, jSnap, sSnap] = await Promise.all([
      getDocs(collection(db, "users", user.uid, "watchlist")),
      getDocs(collection(db, "users", user.uid, "journal")),
      getDocs(collection(db, "users", user.uid, "strategies")),
    ]);
    return { watchlistCount: wSnap.size, journalCount: jSnap.size, strategiesCount: sSnap.size };
  } catch (err) {
    handleFirestoreError(err, OperationType.LIST, `users/${user.uid}`);
  }
}
