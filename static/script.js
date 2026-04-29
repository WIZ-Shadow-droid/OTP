// ========== MODAL FUNCTIONS ==========

// Open modal for restock or get stock
function openModal(action, productId, productName) {
    if (action === 'restock') {
        // Set values for restock modal
        document.getElementById('restock-product-id').value = productId;
        document.getElementById('restock-product-name').textContent = productName;
        document.getElementById('restock-quantity').value = '';
        
        // Show modal
        document.getElementById('restockModal').style.display = 'block';
    } else if (action === 'getstock') {
        // Set values for get stock modal
        document.getElementById('getstock-product-id').value = productId;
        document.getElementById('getstock-product-name').textContent = productName;
        document.getElementById('getstock-quantity').value = '';
        
        // Show modal
        document.getElementById('getstockModal').style.display = 'block';
    }
}

// Close modal
function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Close modal when clicking outside
window.onclick = function(event) {
    const restockModal = document.getElementById('restockModal');
    const getstockModal = document.getElementById('getstockModal');
    
    if (event.target === restockModal) {
        restockModal.style.display = 'none';
    }
    if (event.target === getstockModal) {
        getstockModal.style.display = 'none';
    }
}

// ========== AUTO-HIDE ALERTS ==========
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert');
    
    alerts.forEach(alert => {
        // Auto-hide after 5 seconds
        setTimeout(() => {
            alert.style.animation = 'fadeOut 0.5s';
            setTimeout(() => {
                alert.remove();
            }, 500);
        }, 5000);
    });
});

// Fade out animation
const style = document.createElement('style');
style.textContent = `
    @keyframes fadeOut {
        from { opacity: 1; }
        to { opacity: 0; }
    }

    document.addEventListener('DOMContentLoaded', () => {
    const rows = document.querySelectorAll('tr');
    rows.forEach((row, index) => {
        row.style.opacity = '0';
        row.style.transform = 'translateY(20px)';
        setTimeout(() => {
            row.style.transition = 'all 0.5s ease-out';
            row.style.opacity = '1';
            row.style.transform = 'translateY(0)';
        }, index * 100); // Cascading reveal effect
    });
});
`;
document.head.appendChild(style);