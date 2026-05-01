import React from 'react';
import { OrderForm } from './components/OrderForm';
import { OrderHistory } from './components/OrderHistory';
import { LiveLogs } from './components/LiveLogs';
import styles from './App.module.css';

function App() {
  return (
    <div className={styles.app}>
      <header className={styles.header}>
        <h1 className={styles.title}>Binance Futures Bot</h1>
        <div className={styles.badge}>Testnet Active</div>
      </header>
      
      <main className={styles.main}>
        <div className={styles.leftColumn}>
          <OrderForm />
          <LiveLogs />
        </div>
        
        <div className={styles.rightColumn}>
          <OrderHistory />
        </div>
      </main>
    </div>
  );
}

export default App;
