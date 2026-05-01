import React, { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { useOrderStore } from '../store/useOrderStore';
import styles from './LiveLogs.module.css';

export const LiveLogs: React.FC = () => {
  const { logs, addLog, clearLogs } = useOrderStore();
  const logsEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const sse = new EventSource('http://localhost:8000/api/logs/stream');
    
    sse.onmessage = (e) => {
      if (e.data) {
        addLog(e.data);
      }
    };

    sse.onerror = () => {
      console.log('SSE Error / Disconnected');
    };

    return () => sse.close();
  }, [addLog]);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const renderLog = (logString: string, i: number) => {
    try {
      const parsed = JSON.parse(logString);
      return (
        <div key={i} className={styles.logEntry}>
          <span className={styles.time}>[{parsed.asctime?.split(',')[0]}]</span>
          <span className={parsed.levelname === 'ERROR' ? styles.levelERROR : styles.levelINFO}>
            {parsed.levelname}
          </span>
          <span style={{ color: '#fff' }}>{parsed.name}</span>: {parsed.message}{' '}
          {parsed.params && <span style={{ color: '#8b5cf6' }}>{JSON.stringify(parsed.params)}</span>}
          {parsed.url && <span style={{ color: '#8b5cf6' }}>url={parsed.url}</span>}
        </div>
      );
    } catch {
      return <div key={i} className={styles.logEntry}>{logString}</div>;
    }
  };

  return (
    <motion.div 
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className={styles.container}
    >
      <div className={styles.header}>
        Live System Logs (SSE)
        <button className={styles.clearBtn} onClick={clearLogs}>Clear</button>
      </div>
      <div className={styles.logs}>
        {logs.length === 0 ? (
          <div className={styles.empty}>Listening for live events...</div>
        ) : (
          logs.map((log, i) => renderLog(log, i))
        )}
        <div ref={logsEndRef} />
      </div>
    </motion.div>
  );
};
