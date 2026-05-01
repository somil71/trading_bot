import { create } from 'zustand';

export interface Order {
  id: number;
  order_id?: number;
  symbol: string;
  side: string;
  order_type: string;
  status: string;
  quantity: number;
  price?: number;
  executed_qty: number;
  avg_price: number;
  error?: string;
  timestamp: string;
}

interface OrderStore {
  orders: Order[];
  logs: string[];
  fetchOrders: () => Promise<void>;
  addLog: (log: string) => void;
  clearLogs: () => void;
}

export const useOrderStore = create<OrderStore>((set) => ({
  orders: [],
  logs: [],
  fetchOrders: async () => {
    try {
      const res = await fetch('http://localhost:8000/api/orders');
      if (res.ok) {
        const data = await res.json();
        set({ orders: data.orders });
      }
    } catch (e) {
      console.error("Failed to fetch orders", e);
    }
  },
  addLog: (log) => set((state) => ({ logs: [...state.logs.slice(-99), log] })),
  clearLogs: () => set({ logs: [] }),
}));
