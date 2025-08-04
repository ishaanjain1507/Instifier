import React from 'react';
import { Order, CartItem } from '../../types/admin';
import { formatCurrency, formatDate } from '../../utils/admin';
import { X, User, ShoppingCart, Package, Calendar } from 'lucide-react';

interface OrderDetailsModalProps {
  isOpen: boolean;
  order: Order | null;
  userCart?: CartItem[];
  onClose: () => void;
  onUpdateStatus: (orderId: string, status: string) => void;
}

export const OrderDetailsModal: React.FC<OrderDetailsModalProps> = ({
  isOpen,
  order,
  userCart,
  onClose,
  onUpdateStatus
}) => {
  if (!isOpen || !order) return null;

  const shortlistedItems = userCart?.filter(item => item.option === 'shortlist') || [];
  const totalCartValue = userCart?.filter(item => item.option !== 'shortlist').length || 0;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b">
          <h2 className="text-2xl font-bold text-gray-900">Order Details</h2>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Order Summary */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-blue-50 p-4 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <Package className="w-5 h-5 text-blue-600" />
                <span className="font-semibold text-blue-900">Order Info</span>
              </div>
              <p className="text-sm text-gray-600">ID: {order._id}</p>
              <p className="text-lg font-bold text-blue-700">{formatCurrency(order.total_price)}</p>
            </div>

            <div className="bg-green-50 p-4 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <User className="w-5 h-5 text-green-600" />
                <span className="font-semibold text-green-900">Customer</span>
              </div>
              <p className="font-medium">{order.user_id}</p>
              <p className="text-sm text-gray-600">{order.items.length} items</p>
            </div>

            <div className="bg-purple-50 p-4 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <Calendar className="w-5 h-5 text-purple-600" />
                <span className="font-semibold text-purple-900">Date</span>
              </div>
              <p className="font-medium">{formatDate(order.created_at)}</p>
              <div className="flex items-center gap-2 mt-2">
                <span className="text-sm">Status:</span>
                <select
                  value={order.status || 'pending'}
                  onChange={(e) => onUpdateStatus(order._id, e.target.value)}
                  className="text-sm px-2 py-1 border rounded"
                >
                  <option value="pending">Pending</option>
                  <option value="confirmed">Confirmed</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Completed</option>
                  <option value="cancelled">Cancelled</option>
                </select>
              </div>
            </div>
          </div>

          {/* Order Items */}
          <div>
            <h3 className="text-lg font-semibold mb-4">Order Items</h3>
            <div className="space-y-3">
              {order.items.map((item, index) => (
                <div key={index} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-gray-200 rounded-full flex items-center justify-center">
                      <User className="w-6 h-6 text-gray-600" />
                    </div>
                    <div>
                      <a
                        href={`https://instagram.com/${item.username || item.creator_id}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-medium text-blue-700 hover:underline"
                      >
                        @{item.username || item.creator_id}
                      </a>
                      <p className="text-sm text-gray-600 capitalize">{item.option.replace('+', ' + ')}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    {item.price ? (
                      <span className="font-semibold">{formatCurrency(item.price)}</span>
                    ) : (
                      <span className="text-gray-500">Included</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* User's Current Cart (if available) */}
          {userCart && userCart.length > 0 && (
            <div>
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <ShoppingCart className="w-5 h-5" />
                Customer's Current Cart
              </h3>
              
              {/* Cart Summary */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                <div className="bg-yellow-50 p-4 rounded-lg">
                  <h4 className="font-semibold text-yellow-900 mb-2">Shortlisted Creators</h4>
                  <p className="text-2xl font-bold text-yellow-700">{shortlistedItems.length}</p>
                  <p className="text-sm text-gray-600">Ready to convert to orders</p>
                </div>
                <div className="bg-orange-50 p-4 rounded-lg">
                  <h4 className="font-semibold text-orange-900 mb-2">Service Items</h4>
                  <p className="text-2xl font-bold text-orange-700">{totalCartValue}</p>
                  <p className="text-sm text-gray-600">Paid services in cart</p>
                </div>
              </div>

              {/* Cart Items */}
              <div className="max-h-60 overflow-y-auto">
                <div className="space-y-2">
                  {userCart.map((item, index) => (
                    <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded">
                      <div>
                        <span className="font-medium">@{item.username || item.creator_id}</span>
                        <span className={`ml-2 px-2 py-1 rounded text-xs ${
                          item.option === 'shortlist' 
                            ? 'bg-yellow-100 text-yellow-800' 
                            : 'bg-blue-100 text-blue-800'
                        }`}>
                          {item.option}
                        </span>
                      </div>
                      <span className="text-sm text-gray-500">
                        {formatDate(item.added_at)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Notes */}
          {order.notes && (
            <div>
              <h3 className="text-lg font-semibold mb-2">Notes</h3>
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-gray-700">{order.notes}</p>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex justify-end gap-3 p-6 border-t bg-gray-50">
          <button
            onClick={onClose}
            className="px-6 py-2 text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-100 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
