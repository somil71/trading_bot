import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { OrderSide, OrderType, PlaceOrderRequest, OrderHistoryItem } from '../api/types';
import { apiClient, ApiError } from '../api/client';
import { useOrderStore } from '../store/orderStore';
import { useOrderHistory } from '../hooks/useOrderHistory';
import styles from './OrderForm.module.css';

export const OrderForm: React.FC = () => {
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [side, setSide] = useState<OrderSide>('BUY');
  const [orderType, setOrderType] = useState<OrderType>('MARKET');
  const [quantity, setQuantity] = useState('0.001');
  const [price, setPrice] = useState('');
  const [slices, setSlices] = useState('5');
  const [interval, setInterval] = useState('30');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [result, setResult] = useState<OrderHistoryItem | null>(null);

  const { isPlacing, setPlacing, lastError, setError } = useOrderStore();
  const { refetch } = useOrderHistory();

  const validate = () => {
    const errs: Record<string, string> = {};
    if (!symbol) errs.symbol = 'Required';
    if (!quantity || isNaN(Number(quantity)) || Number(quantity) <= 0) errs.quantity = 'Invalid qty';
    if (orderType !== 'MARKET' && (!price || isNaN(Number(price)) || Number(price) <= 0)) errs.price = 'Invalid price';
    if (orderType === 'TWAP') {
      if (!slices || isNaN(Number(slices))) errs.slices = 'Invalid slices';
      if (!interval || isNaN(Number(interval))) errs.interval = 'Invalid interval';
    }
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    
    setPlacing(true);
    setError(null);
    setResult(null);

    const req: PlaceOrderRequest = {
      symbol: symbol.toUpperCase(),
      side,
      order_type: orderType,
      quantity: Number(quantity),
    };
    if (orderType !== 'MARKET') req.price = Number(price);
    if (orderType === 'TWAP') {
      req.twap_slices = Number(slices);
      req.twap_interval_seconds = Number(interval);
    }

    try {
      const res = await apiClient.placeOrder(req);
      setResult(res);
      refetch();
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setError(err.detail || err.message);
      } else {
        setError(err instanceof Error ? err.message : 'Unknown error');
      }
    } finally {
      setPlacing(false);
    }
  };

  return (
    <div className={styles.panel}>
      <div className={styles.header}>Place Order</div>
      
      <AnimatePresence mode="wait">
        {!isPlacing && !result ? (
          <motion.form 
            key="form"
            onSubmit={onSubmit} 
            exit={{ opacity: 0, height: 0 }}
            className={styles.formLayout}
          >
            <div className={styles.field}>
              <span className={styles.label}>Symbol</span>
              <input className={styles.input} value={symbol} onChange={e => setSymbol(e.target.value.toUpperCase())} />
              {fieldErrors.symbol && <span className={styles.error}>{fieldErrors.symbol}</span>}
            </div>

            <div className={styles.field}>
              <span className={styles.label}>Side</span>
              <div className={styles.sideToggles}>
                <button type="button" className={`${styles.btnToggle} ${side === 'BUY' ? styles.activeBuy : ''}`} onClick={() => setSide('BUY')}>BUY</button>
                <button type="button" className={`${styles.btnToggle} ${side === 'SELL' ? styles.activeSell : ''}`} onClick={() => setSide('SELL')}>SELL</button>
              </div>
            </div>

            <div className={styles.field}>
              <span className={styles.label}>Order Type</span>
              <select className={styles.select} value={orderType} onChange={e => setOrderType(e.target.value as OrderType)}>
                <option value="MARKET">Market</option>
                <option value="LIMIT">Limit</option>
                <option value="TWAP">TWAP</option>
              </select>
            </div>

            <div className={styles.field}>
              <span className={styles.label}>Quantity</span>
              <input className={styles.input} value={quantity} onChange={e => setQuantity(e.target.value)} />
              {fieldErrors.quantity && <span className={styles.error}>{fieldErrors.quantity}</span>}
            </div>

            {(orderType === 'LIMIT' || orderType === 'TWAP') && (
              <div className={styles.field}>
                <span className={styles.label}>Price</span>
                <input className={styles.input} value={price} onChange={e => setPrice(e.target.value)} />
                {fieldErrors.price && <span className={styles.error}>{fieldErrors.price}</span>}
              </div>
            )}

            {orderType === 'TWAP' && (
              <div className={styles.twapRow}>
                <div className={styles.twapCol}>
                  <span className={styles.label}>Slices</span>
                  <input className={styles.input} value={slices} onChange={e => setSlices(e.target.value)} />
                  {fieldErrors.slices && <span className={styles.error}>{fieldErrors.slices}</span>}
                </div>
                <div className={styles.twapCol}>
                  <span className={styles.label}>Interval (s)</span>
                  <input className={styles.input} value={interval} onChange={e => setInterval(e.target.value)} />
                  {fieldErrors.interval && <span className={styles.error}>{fieldErrors.interval}</span>}
                </div>
              </div>
            )}

            {lastError && <div className={`${styles.error} ${styles.formError}`}>{lastError}</div>}

            <button className={styles.submit} type="submit" disabled={isPlacing}>
              Submit Order
            </button>
          </motion.form>
        ) : isPlacing ? (
          <motion.div key="spinner" className={styles.spinner} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            Processing...
          </motion.div>
        ) : result ? (
          <motion.div 
            key="result" 
            className={styles.resultPanel}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ ease: [0.16, 1, 0.3, 1], duration: 0.4 }}
          >
            <div className={styles.resultHeader}>Order Placed</div>
            <div className={styles.resultRow}><span>Order ID</span><span className={styles.mono}>{result.order_id || '-'}</span></div>
            <div className={styles.resultRow}><span>Status</span><span className={styles.mono}>{result.status}</span></div>
            <div className={styles.resultRow}><span>Executed Qty</span><span className={styles.mono}>{result.executed_qty}</span></div>
            <div className={styles.resultRow}><span>Avg Price</span><span className={styles.mono}>{result.avg_price}</span></div>
            <button className={styles.newOrderBtn} onClick={() => setResult(null)}>New Order</button>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
