"""
Custom Middleware
"""
from accounts.models import AuditLog


class AuditLogMiddleware:
    """
    Middleware to log all user actions
    """
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Log POST, PUT, PATCH, DELETE requests
        if request.method in ['POST', 'PUT', 'PATCH', 'DELETE'] and request.user.is_authenticated:
            # Get IP address
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # Determine action
            action_map = {
                'POST': 'create',
                'PUT': 'update',
                'PATCH': 'update',
                'DELETE': 'delete',
            }
            action = action_map.get(request.method, 'view')
            
            # Log the action (you can customize this based on your needs)
            try:
                AuditLog.objects.create(
                    user=request.user,
                    action=action,
                    model_name=request.path.split('/')[1] if len(request.path.split('/')) > 1 else 'unknown',
                    ip_address=ip_address,
                    changes={'path': request.path, 'method': request.method}
                )
            except Exception:
                # Don't break the request if logging fails
                pass
        
        return response

