'use client';

import { useEffect, useState } from 'react';
import { Order, CartItem } from '../../../types/admin';
import { LoadingSpinner, ErrorDisplay, EmptyState } from '../../../components/admin/CommonComponents';
import { OrderCard } from '../../../components/admin/OrderCard';
import { OrderFilters } from '../../../components/admin/OrderFilters';
import { OrderDetailsModal } from '../../../components/admin/OrderDetailsModal';
import { createApiUrl } from '../../../utils/admin';
import ConfirmationModal from '../../../components/ConfirmationModal';

export default function AdminOrdersPage() {
  const [allOrders, setAllOrders] = useState<Order[]>([]);
  const [filteredOrders, setFilteredOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null);
  const [userCart, setUserCart] = useState<CartItem[]>([]);
  
  // Confirmation modal state
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    order: Order | null;
    type: string;
  }>({
    isOpen: false,
    order: null,
    type: ''
  });

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  const fetchOrders = async () => {
    setLoading(true);
    setError('');
    
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${base}/admin/orders`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }
      
      const json = await res.json();
      if (Array.isArray(json)) {
        setAllOrders(json);
        setFilteredOrders(json);
      } else {
        setError(json.detail || 'Invalid response format');
      }
    } catch {
      setError('Error fetching orders. Please check your connection.');
    } finally {
      setLoading(false);
    }
  };

  const fetchUserCart = async (userId: string) => {
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${base}/admin/users/${userId}/cart`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      
      if (res.ok) {
        const cartData = await res.json();
        setUserCart(cartData.items || []);
      } else {
        console.log('Could not fetch user cart');
        setUserCart([]);
      }
    } catch {
      console.log('Could not fetch user cart');
      setUserCart([]);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, [base]);

  const handleDelete = async (order: Order) => {
    setConfirmModal({
      isOpen: true,
      type: 'delete',
      order: order
    });
  };

  const confirmDelete = async () => {
    if (!confirmModal.order) return;

    try {
      const token = localStorage.getItem('token');
      const reason = prompt('Please provide a reason for deleting this order:');
      if (!reason) {
        alert('Deletion cancelled: Reason is required');
        return;
      }

      const url = createApiUrl(`${base}/admin/orders/${confirmModal.order._id}`, '', {
        confirmation: 'CONFIRM_DELETE',
        reason: reason
      });

      const res = await fetch(url, {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (res.ok) {
        // Remove from both arrays
        setAllOrders(prev => prev.filter(o => o._id !== confirmModal.order!._id));
        setFilteredOrders(prev => prev.filter(o => o._id !== confirmModal.order!._id));
        setConfirmModal({ isOpen: false, type: '', order: null });
        alert('Order deleted successfully');
      } else {
        const errorData = await res.json();
        alert(`Failed to delete order: ${errorData.detail || 'Unknown error'}`);
      }
    } catch {
      alert('Error deleting order');
    }
  };

  const handleStatusChange = async (orderId: string, newStatus: string) => {
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${base}/admin/orders/${orderId}/status`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ status: newStatus }),
      });

      if (res.ok) {
        // Update both arrays
        const updateOrder = (orders: Order[]) =>
          orders.map(order =>
            order._id === orderId ? { ...order, status: newStatus as any } : order
          );
        
        setAllOrders(updateOrder);
        setFilteredOrders(updateOrder);
        
        // Update selected order if it's the same
        if (selectedOrder && selectedOrder._id === orderId) {
          setSelectedOrder({ ...selectedOrder, status: newStatus as any });
        }
      } else {
        alert('Failed to update order status');
      }
    } catch {
      alert('Error updating order status');
    }
  };

  const handleViewDetails = async (order: Order) => {
    setSelectedOrder(order);
    await fetchUserCart(order.user_id);
  };

  if (loading) return <LoadingSpinner message="Loading orders..." />;
  if (error) return <ErrorDisplay message={error} onRetry={fetchOrders} />;

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-100 p-4">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl md:text-4xl font-extrabold mb-8 text-blue-900 tracking-tight drop-shadow-sm text-center">
          Order Management
        </h1>

        {/* Filters */}
        <OrderFilters
          orders={allOrders}
          onFilterChange={setFilteredOrders}
          onRefresh={fetchOrders}
        />

        {/* Orders Grid */}
        {filteredOrders.length === 0 ? (
          <EmptyState
            title="No orders found"
            description="No orders match your current filters, or no orders have been placed yet."
            action={{
              label: "Refresh",
              onClick: fetchOrders
            }}
          />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
            {filteredOrders.map((order) => (
              <OrderCard
                key={order._id}
                order={order}
                onDelete={handleDelete}
                onStatusChange={handleStatusChange}
                onViewDetails={handleViewDetails}
              />
            ))}
          </div>
        )}

        {/* Order Details Modal */}
        <OrderDetailsModal
          isOpen={!!selectedOrder}
          order={selectedOrder}
          userCart={userCart}
          onClose={() => {
            setSelectedOrder(null);
            setUserCart([]);
          }}
          onUpdateStatus={handleStatusChange}
        />

        {/* Confirmation Modal */}
        <ConfirmationModal
          isOpen={confirmModal.isOpen}
          onClose={() => setConfirmModal({ isOpen: false, type: '', order: null })}
          onConfirm={confirmDelete}
          title="Delete Order"
          message={
            confirmModal.order
              ? `Are you sure you want to delete order for user "${confirmModal.order.user_id}" worth ₹${confirmModal.order.total_price}? This action cannot be undone.`
              : ''
          }
          requireTyping="CONFIRM_DELETE"
          type="danger"
        />
      </div>
    </main>
  );
}