import React, { useEffect } from 'react';
import { useOrderStore } from '../store/useOrderStore';
import styles from './OrderHistory.module.css';
import { motion } from 'framer-motion';

export const OrderHistory: React.FC = () => {
  const { orders, fetchOrders } = useOrderStore();

  useEffect(() => {
    fetchOrders();
  }, [fetchOrders]);

  return (
    <motion.div 
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.1 }}
      className={styles.container}
    >
      <div className={styles.title}>
        Order History
        <button className={styles.refreshBtn} onClick={fetchOrders}>Refresh</button>
      </div>
      
      <div className={styles.tableWrapper}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th className={styles.th}>Time</th>
              <th className={styles.th}>Symbol</th>
              <th className={styles.th}>Type</th>
              <th className={styles.th}>Side</th>
              <th className={styles.th}>Qty / Price</th>
              <th className={styles.th}>Status</th>
              <th className={styles.th}>Exec Qty / Avg Px</th>
            </tr>
          </thead>
          <tbody>
            {orders.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
                  No orders found.
                </td>
              </tr>
            ) : orders.map((o) => (
              <tr key={o.id} className={styles.tr}>
                <td className={styles.td}>{new Date(o.timestamp).toLocaleString()}</td>
                <td className={styles.td}>{o.symbol}</td>
                <td className={styles.td}>{o.order_type}</td>
                <td className={`${styles.td} ${o.side === 'BUY' ? styles.sideBUY : styles.sideSELL}`}>{o.side}</td>
                <td className={styles.td}>{o.quantity} {o.price ? `@ ${o.price}` : ''}</td>
                <td className={`${styles.td} ${o.status.includes('COMPLETED') || o.status === 'FILLED' ? styles.statusFILLED : o.status === 'FAILED' ? styles.statusFAILED : ''}`}>
                  {o.status} {o.error && <span title={o.error} style={{cursor: 'help'}}>ℹ️</span>}
                </td>
                <td className={styles.td}>{o.executed_qty} {o.avg_price ? `@ ${o.avg_price}` : ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </motion.div>
  );
};
