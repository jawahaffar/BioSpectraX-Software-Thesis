"""
Login Interfaces Package

This package contains the authentication and login system for the 
Hyperspectral Analysis System with role-based access control.

Available interfaces:
- LoginInterface: Main login window with role selection
- AuthenticationManager: Handles user authentication and role management

Supported roles:
- Doctor: Access to medical analysis interface
- Researcher: Access to research tools and data  
- Programmer: Access to code navigator and admin privileges
"""

from .login_interface import LoginInterface, AuthenticationManager

__all__ = ['LoginInterface', 'AuthenticationManager']

