export type UserRole = "owner" | "mechanic" | "admin";

export type User = {
  id: string;
  // Optional; show displayName(user), which falls back to the email.
  username: string | null;
  email: string;
  role: UserRole;
  createdAt: string;
  updatedAt: string;
};

export type Page<T> = {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
};

export type PageParams = {
  page?: number;
  pageSize?: number;
  search?: string;
};

export type AuthResponse = {
  accessToken: string;
  tokenType: string;
  user: User;
};

export type FuelType = "petrol" | "diesel" | "hybrid" | "electric" | "lpg";

export type AdminVehicle = Vehicle & {
  owner: { id: string; username: string | null; email: string };
};

export type Vehicle = {
  id: string;
  ownerId: string;
  make: string;
  model: string;
  year: number;
  fuelType: FuelType;
  licensePlate: string;
  vin: string | null;
  mileage: number;
  color: string | null;
  photo: string | null;
  createdAt: string;
  updatedAt: string;
};

export type RuleScope = "system" | "custom";

export type MaintenanceRule = {
  id: string;
  scope: RuleScope;
  vehicleId: string | null;
  // null means every fuel type
  fuelTypes: string[] | null;
  category: string | null;
  ruleName: string;
  description: string | null;
  intervalKm: number | null;
  intervalMonths: number | null;
  createdAt: string;
  updatedAt: string;
};

// A rule as it applies to one vehicle: intervalKm / intervalMonths are the ones in effect.
export type VehicleMaintenanceRule = MaintenanceRule & {
  isCustomized: boolean;
  defaultIntervalKm: number | null;
  defaultIntervalMonths: number | null;
};

export type MaintenanceRecord = {
  id: string;
  vehicleId: string;
  ruleId: string | null;
  title: string;
  description: string | null;
  serviceDate: string;
  mileageAtService: number;
  cost: string | null;
  workshop: string | null;
  notes: string | null;
  receiptUrl: string | null;
  createdAt: string;
  updatedAt: string;
};

export type ExpenseCategory =
  | "fuel"
  | "maintenance"
  | "insurance"
  | "tax"
  | "tolls"
  | "parking"
  | "inspection"
  | "washing"
  | "parts"
  | "fines"
  | "roadside_assistance"
  | "other";

export type ExpenseSummary = {
  total: string;
  count: number;
  byCategory: { category: ExpenseCategory; total: string; count: number }[];
};

export type Expense = {
  id: string;
  vehicleId: string;
  maintenanceRecordId: string | null;
  category: ExpenseCategory;
  amount: string;
  date: string;
  description: string | null;
  receiptUrl: string | null;
  createdFromRecord: boolean;
  createdAt: string;
  updatedAt: string;
};

export type ReminderStatus = "due_soon" | "overdue";

export type Reminder = {
  id: string;
  vehicleId: string;
  maintenanceRuleId: string;
  baselineRecordId: string;
  status: ReminderStatus;
  dismissed: boolean;
  dismissedByUser: boolean;
  dismissedAt: string | null;
  createdAt: string;
  updatedAt: string;
};

export type MaintenanceDueStatus = "ok" | "due_soon" | "overdue" | "no_history";

export type MaintenanceStatus = {
  ruleId: string;
  ruleName: string;
  scope: RuleScope;
  isCustomized: boolean;
  category: string | null;
  intervalKm: number | null;
  intervalMonths: number | null;
  lastServiceDate: string | null;
  lastMileage: number | null;
  lastRecordId: string | null;
  remainingKm: number | null;
  remainingDays: number | null;
  status: MaintenanceDueStatus;
};

export type MessageRole = "user" | "assistant";

export type ChatMessage = {
  id: string;
  role: MessageRole;
  content: string;
  createdAt: string;
};

export type Conversation = {
  id: string;
  vehicleId: string | null;
  title: string;
  createdAt: string;
  updatedAt: string;
};

export type ConversationDetail = Conversation & { messages: ChatMessage[] };

export type ChatExchange = {
  userMessage: ChatMessage;
  assistantMessage: ChatMessage;
};

export type AdminStats = {
  totalUsers: number;
  newUsersLast30Days: number;
  usersByRole: Record<UserRole, number>;
  totalVehicles: number;
  totalMaintenanceRecords: number;
  totalExpenses: number;
  totalExpenseAmount: string;
  systemRules: number;
  customRules: number;
  totalConversations: number;
  aiMessagesToday: number;
};
