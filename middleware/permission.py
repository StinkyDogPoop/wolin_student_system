"""
权限中间件 - 基于角色的访问控制 (RBAC)
"""
from fastapi import HTTPException, Depends
from security import require_auth_or_api_key
from dtos.token import CurrentUser


class PermissionChecker:
    """
    权限检查器
    - teacher: 全部权限
    - student: 查询权限 + AI问答/生图权限
    """

    def __init__(self, allowed_roles: list[str] = None, require_permissions: list[str] = None):
        self.allowed_roles = allowed_roles or []
        self.require_permissions = require_permissions or []

    def __call__(self, current_user: CurrentUser = Depends(require_auth_or_api_key)):
        # 检查角色权限
        if self.allowed_roles and current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"权限不足，仅 {'/'.join(self.allowed_roles)} 可访问"
            )

        # 检查功能权限
        for permission in self.require_permissions:
            if not self._has_permission(current_user.role, permission):
                raise HTTPException(
                    status_code=403,
                    detail=f"权限不足：{permission}"
                )

        return current_user

    def _has_permission(self, role: str, permission: str) -> bool:
        """检查角色是否具有特定权限"""
        if role == "teacher":
            return True
        student_permissions = {"query", "ai_chat", "ai_image"}
        return permission in student_permissions


require_teacher = PermissionChecker(allowed_roles=["teacher"])
require_student_or_teacher = PermissionChecker(allowed_roles=["student", "teacher"])
require_authenticated = PermissionChecker()
