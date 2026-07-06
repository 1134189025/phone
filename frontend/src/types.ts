export type PhoneStatus = "available" | "unavailable";

export type PhoneCode = {
  id: number;
  phoneNumber: string;
  rawPhoneNumber?: string;
  codeUrl?: string;
  status: PhoneStatus;
  createdAt?: string | null;
  updatedAt?: string | null;
  lastCheckedAt?: string | null;
  lastError?: string | null;
  latestCode?: string | null;
  rawText?: string | null;
  messageTime?: string | null;
  fetchedAt?: string | null;
};

export type ImportResult = {
  imported: number;
  updated: number;
  skipped: Array<{
    lineNumber: number;
    rawText: string;
    reason: string;
  }>;
};

export type RandomPhone = {
  id: number;
  phoneNumber: string;
  rawPhoneNumber?: string;
};
