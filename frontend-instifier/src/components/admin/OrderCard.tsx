import React from 'react';
import { Order } from '../../types/admin';
import { formatCurrency, formatDate, getStatusColor } from '../../utils/admin';

interface OrderCardProps {
  order: Order;
  onDelete: (order: Order) => void;
  onStatusChange: (orderId: string, status: string) => void;
  onViewDetails: (order: Order) => void;
}

export const OrderCard: React.FC<OrderCardProps> = ({ 
  order, 
  onDelete, 
  onStatusChange, 
  onViewDetails 
}) => {
  const statusColorClass = getStatusColor(order.status || 'pending');

  return (
    <div className="bg-gray-50 rounded-xl shadow p-6 flex flex-col gap-3">
      {/* Header */}
      <div className="flex justify-between items-start mb-2">
        <div>
          <span className="font-medium text-blue-800">User: {order.user_id}</span>
          <div className="text-xs text-gray-500 mt-1">
            Order ID: {order._id.slice(-6)}
          </div>
        </div>
        <div className="text-right">
          <span className="text-green-700 font-bold text-lg">
            {formatCurrency(order.total_price)}
          </span>
          <div className={`text-xs px-2 py-1 rounded-full inline-block ml-2 ${statusColorClass}`}>
            {order.status || 'pending'}
          </div>
        </div>
      </div>

      {/* Date */}
      <div className="text-sm text-gray-500">
        {formatDate(order.created_at)}
      </div>

      {/* Items */}
      <div className="space-y-1">
        <h4 className="text-sm font-medium text-gray-700">Items:</h4>
        <ul className="ml-2 space-y-1">
          {order.items.map((item, i) => (
            <li key={i} className="text-sm flex justify-between">
              <span>
                <a
                  href={`https://instagram.com/${item.username || item.creator_id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-bold text-blue-700 hover:underline"
                >
                  {item.username || item.creator_id}
                </a>
                <span className="text-gray-600 ml-1">({item.option})</span>
              </span>
              {item.price && (
                <span className="text-gray-600">{formatCurrency(item.price)}</span>
              )}
            </li>
          ))}
        </ul>
      </div>

      {/* Notes */}
      {order.notes && (
        <div className="text-sm">
          <span className="font-medium text-gray-700">Notes:</span>
          <p className="text-gray-600 mt-1">{order.notes}</p>
        </div>
      )}

      {/* Actions */}
      <div className="flex flex-wrap gap-2 mt-4 pt-3 border-t border-gray-200">
        <button
          onClick={() => onViewDetails(order)}
          className="px-3 py-1 bg-blue-500 text-white rounded hover:bg-blue-600 transition-colors text-sm font-medium"
        >
          View Details
        </button>
        
        <select
          value={order.status || 'pending'}
          onChange={(e) => onStatusChange(order._id, e.target.value)}
          className="px-2 py-1 border rounded text-sm focus:ring-2 focus:ring-blue-400"
        >
          <option value="pending">Pending</option>
          <option value="confirmed">Confirmed</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>

        <button
          onClick={() => onDelete(order)}
          className="px-3 py-1 bg-red-500 text-white rounded hover:bg-red-600 transition-colors text-sm font-medium ml-auto"
        >
          Delete
        </button>
      </div>
    </div>
  );
};
