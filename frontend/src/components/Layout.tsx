import React from 'react';
import { StatusBar } from './StatusBar';
import { OrderForm } from './OrderForm';
import { OrderHistory } from './OrderHistory';
import { LogStream } from './LogStream';
import styles from './Layout.module.css';
import { motion } from 'framer-motion';

export const Layout: React.FC = () => {
  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <div className={styles.title}>PrimeTrade Bot</div>
        <StatusBar />
      </header>
      <main className={styles.main}>
        <motion.div 
          className={styles.left}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ ease: [0.16, 1, 0.3, 1], duration: 0.4, delay: 0 }}
        >
          <OrderForm />
        </motion.div>
        <div className={styles.right}>
          <motion.div 
            className={styles.panelContainer}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ ease: [0.16, 1, 0.3, 1], duration: 0.4, delay: 0.08 }}
          >
            <LogStream />
          </motion.div>
          <motion.div 
            className={styles.panelContainer}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ ease: [0.16, 1, 0.3, 1], duration: 0.4, delay: 0.16 }}
          >
            <OrderHistory />
          </motion.div>
        </div>
      </main>
    </div>
  );
};
