function openUserControlPanel() {
    document.getElementById("UserControlPanel").style.display = "block";
    document.querySelector('.overlay').style.display = 'block'; // Show the overlay

    
    fetch('/admin/users')
        .then(response => response.json())
        .then(users => {
            const tbody = document.querySelector('.user-table tbody');
            tbody.innerHTML = '';
            
            users.forEach(user => {
                const row = `
                    <tr data-user-id="${user.id}">
                        <td>
                            <div class="role-display role-${user.web_role}" onclick="toggleRoleOptions(${user.id}, this)">
                                <span>${user.web_role.toUpperCase()}</span>
                                <div class="role-options" data-user-id="${user.id}">
                                    <div class="role-option ${user.web_role === 'user' ? 'selected' : ''}" 
                                         onclick="updateRole(${user.id}, 'user', this)">
                                        USER
                                    </div>
                                    <div class="role-option ${user.web_role === 'admin' ? 'selected' : ''}" 
                                         onclick="updateRole(${user.id}, 'admin', this)">
                                        ADMIN
                                    </div>
                                </div>
                            </div>
                        </td>
                        <td>${user.username}</td>
                        <td>${user.email}</td>
                        <td>${new Date(user.created_at).toLocaleDateString()}</td>
                        <td>
                            <button class="action-btn-edit-btn" onclick="editUserDocumentAccess(${user.id}, event)">
                                <i class="fas fa-edit"></i>
                            </button>
                            <button class="action-btn-delete-btn" onclick="deleteUser(${user.id})">
                                <i class="fas fa-trash"></i>
                            </button>
                        </td>
                    </tr>
                `;
                tbody.innerHTML += row;
            });
        })
        .catch(error => {
            console.error('Error loading users:', error);
            Swal.fire({
                title: 'Error!',
                text: 'Failed to load user data.',
                icon: 'error',
                confirmButtonColor: '#3085d6'
            });
        });
}


function toggleRoleOptions(userId, element) {
    // Close any other open role options
    const allOptions = document.querySelectorAll('.role-options');
    allOptions.forEach(options => {
        if (options.parentElement !== element) {
            options.style.display = 'none';
        }
    });

    // Toggle the clicked role options
    const options = element.querySelector('.role-options');
    options.style.display = options.style.display === 'block' ? 'none' : 'block';

    // Add click outside listener
    document.addEventListener('click', function closeOptions(e) {
        if (!element.contains(e.target)) {
            options.style.display = 'none';
            document.removeEventListener('click', closeOptions);
        }
    });
}

function updateRole(userId, newRole, optionElement) {
    const roleDisplay = optionElement.closest('.role-display');
    const roleSpan = roleDisplay.querySelector('span');
    
    $.ajax({
        url: `/admin/user/${userId}/role`,
        type: 'PUT',
        contentType: 'application/json',
        data: JSON.stringify({ role: newRole }),
        success: function(response) {
            if (response.success) {
                // Update the display
                roleSpan.textContent = newRole.toUpperCase();
                roleDisplay.className = `role-display role-${newRole}`;
                
                // Update selected states
                const options = roleDisplay.querySelectorAll('.role-option');
                options.forEach(option => {
                    option.classList.toggle('selected', option === optionElement);
                });
                
                // Hide the options
                roleDisplay.querySelector('.role-options').style.display = 'none';
            } else {
                alert(`Error updating role: ${response.message}`);
            }
        },
        error: function(error) {
            console.error("Error updating user role:", error);
            alert("Failed to update role. Please try again.");
        }
    });
}
function editUserDocumentAccess(userId, event) {
    event.stopPropagation();
    
    // Remove any existing permission boxes and backdrops
    const existingBoxes = document.querySelectorAll('.permission-box, .permission-backdrop');
    existingBoxes.forEach(box => box.remove());
    
    // Create backdrop
    const backdrop = document.createElement('div');
    backdrop.className = 'permission-backdrop';
    document.body.appendChild(backdrop);
    
    // Create permission box
    const permissionBox = document.createElement('div');
    permissionBox.className = 'permission-box';
    
    const buttonRect = event.target.closest('button').getBoundingClientRect();
    permissionBox.style.position = 'fixed';
    permissionBox.style.left = `${buttonRect.left - permissionBox.offsetWidth - 220}px`;
    permissionBox.style.top = `${buttonRect.top}px`;
    
    // Rest of your existing permission box code...
    fetch(`/user/${userId}/permissions`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(permissionString => {
            const permissions = permissionString.split(',');
            
            permissionBox.innerHTML = `
                <div class="permission-header">Document Permission</div>
                <div class="permission-content">
                    <label class="permission-option">
                        <input type="checkbox" name="Science" 
                            ${permissions.includes('Science') ? 'checked' : ''}>
                        Science
                    </label>
                    <label class="permission-option">
                        <input type="checkbox" name="Apologetic" 
                            ${permissions.includes('Apologetic') ? 'checked' : ''}>
                        Apologetic
                    </label>
                    <label class="permission-option">
                        <input type="checkbox" name="Ethic" 
                            ${permissions.includes('Ethic') ? 'checked' : ''}>
                        Ethic
                    </label>
                    <button class="permission-confirm-btn" onclick="updatePermissions(${userId}, this)">
                        Confirm
                    </button>
                </div>
            `;
            
            document.body.appendChild(permissionBox);
            
            // Update click handler to also remove backdrop
            document.addEventListener('click', function closePermissionBox(e) {
                if (!permissionBox.contains(e.target) && 
                    !event.target.closest('button').contains(e.target)) {
                    permissionBox.remove();
                    backdrop.remove();
                    document.removeEventListener('click', closePermissionBox);
                }
            });
        })
        .catch(error => {
            console.error('Error fetching permissions:', error);
            backdrop.remove(); // Remove backdrop if there's an error
            Swal.fire({
                title: 'Error!',
                text: 'Failed to load user permissions. Please try again.',
                icon: 'error',
                confirmButtonColor: '#3085d6'
            });
        });
}

function updatePermissions(userId, confirmButton) {
    const permissionBox = confirmButton.closest('.permission-box');
    const checkboxes = permissionBox.querySelectorAll('input[type="checkbox"]');
    const selectedPermissions = Array.from(checkboxes)
        .filter(cb => cb.checked)
        .map(cb => cb.name)
        .join(',');

    fetch(`/user/${userId}/permissions`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ permissions: selectedPermissions })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return response.json();
    })
    .then(response => {
        if (response.success) {
            permissionBox.remove();
            document.querySelector('.permission-backdrop')?.remove();
            
            // Update dropdown permissions
            refreshCategoryPermissions(selectedPermissions);
            
            Swal.fire({
                title: 'Updated!',
                text: 'Document permissions updated successfully.',
                icon: 'success',
                confirmButtonColor: '#3085d6',
                timer: 1500
            });
        } else {
            throw new Error(response.message || 'Failed to update permissions');
        }
    })
    .catch(error => {
        console.error('Error updating permissions:', error);
        Swal.fire({
            title: 'Error!',
            text: error.message || 'Failed to update permissions. Please try again.',
            icon: 'error',
            confirmButtonColor: '#3085d6'
        });
    });
}


// function updatePermissions(userId, confirmButton) {
//     const permissionBox = confirmButton.closest('.permission-box');
//     const checkboxes = permissionBox.querySelectorAll('input[type="checkbox"]');
//     const selectedPermissions = Array.from(checkboxes)
//         .filter(cb => cb.checked)
//         .map(cb => cb.name)
//         .join(','); // Join permissions with commas to match database format

//     // Updated fetch URL to match the backend route
//     fetch(`/user/${userId}/permissions`, {
//         method: 'PUT',
//         headers: {
//             'Content-Type': 'application/json'
//         },
//         body: JSON.stringify({ permissions: selectedPermissions })
//     })
//     .then(response => {
//         if (!response.ok) {
//             throw new Error('Network response was not ok');
//         }
//         return response.json();
//     })
//     .then(response => {
//         if (response.success) {
//             permissionBox.remove();
//             Swal.fire({
//                 title: 'Updated!',
//                 text: 'Document permissions updated successfully.',
//                 icon: 'success',
//                 confirmButtonColor: '#3085d6',
//                 timer: 1500
//             });
//         } else {
//             throw new Error(response.message || 'Failed to update permissions');
//         }
//     })
//     .catch(error => {
//         console.error('Error updating permissions:', error);
//         Swal.fire({
//             title: 'Error!',
//             text: error.message || 'Failed to update permissions. Please try again.',
//             icon: 'error',
//             confirmButtonColor: '#3085d6'
//         });
//     });
// }

function deleteUser(userId) {
    Swal.fire({
        title: 'Are you sure?',
        text: "You won't be able to revert this user deletion!",
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#d33',
        cancelButtonColor: '#3085d6',
        confirmButtonText: 'Yes, delete it!',
        cancelButtonText: 'Cancel'
    }).then((result) => {
        if (result.isConfirmed) {
            // Send delete request to server
            $.ajax({
                url: `/admin/user/${userId}`,
                type: 'DELETE',
                success: function(response) {
                    // Remove the user row from the table
                    const userRow = document.querySelector(`tr[data-user-id="${userId}"]`);
                    if (userRow) {
                        userRow.remove();
                    }
                    
                    // Show success message
                    Swal.fire({
                        title: 'Deleted!',
                        text: 'User has been deleted successfully.',
                        icon: 'success',
                        confirmButtonColor: '#3085d6',
                        timer: 1500
                    });
                },
                error: function(xhr, status, error) {
                    console.error('Error deleting user:', error);
                    
                    // Get error message from response if available
                    let errorMessage = 'Something went wrong while deleting the user.';
                    try {
                        const response = JSON.parse(xhr.responseText);
                        errorMessage = response.message || errorMessage;
                    } catch (e) {
                        console.error('Error parsing error response:', e);
                    }
                    
                    // Show error message
                    Swal.fire({
                        title: 'Error!',
                        text: errorMessage,
                        icon: 'error',
                        confirmButtonColor: '#3085d6'
                    });
                }
            });
        }
    });
}


// Global variable to store all users
let allUsers = [];

// Function to initialize user search
function initializeUserSearch() {
    const searchContainer = document.createElement('div');
    searchContainer.className = 'search-container';
    searchContainer.innerHTML = `
        <div class="search-box">
            <input type="text" id="userSearchInput" placeholder="Search by name...">
            <i class="fas fa-search search-icon"></i>
        </div>
        <div class="search-results" id="searchResults"></div>
    `;

    // Insert search container before the user table
    const userTableContainer = document.querySelector('.user-table-container');
    userTableContainer.parentNode.insertBefore(searchContainer, userTableContainer);

    // Add event listener for search input
    const searchInput = document.getElementById('userSearchInput');
    searchInput.addEventListener('input', debounce(handleSearch, 300));

    // Initialize users data
    fetchAndStoreUsers();
}

// Debounce function to limit API calls
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Fetch and store users
function fetchAndStoreUsers() {
    fetch('/admin/users')
        .then(response => response.json())
        .then(users => {
            allUsers = users;
        })
        .catch(error => {
            console.error('Error fetching users:', error);
            Swal.fire({
                title: 'Error!',
                text: 'Failed to load user data.',
                icon: 'error',
                confirmButtonColor: '#3085d6'
            });
        });
}

// Handle search functionality
function handleSearch(event) {
    const searchTerm = event.target.value.toLowerCase();
    const filteredUsers = allUsers.filter(user => 
        user.username.toLowerCase().includes(searchTerm)
    );
    
    updateUserTable(filteredUsers);
}

// Update user table with filtered results
function updateUserTable(users) {
    const tbody = document.querySelector('.user-table tbody');
    tbody.innerHTML = '';
    
    if (users.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="no-results">No users found</td>
            </tr>
        `;
        return;
    }
    
    users.forEach(user => {
        const row = `
            <tr data-user-id="${user.id}">
                <td>
                    <div class="role-display role-${user.web_role}" onclick="toggleRoleOptions(${user.id}, this)">
                        <span>${user.web_role.toUpperCase()}</span>
                        <div class="role-options" data-user-id="${user.id}">
                            <div class="role-option ${user.web_role === 'user' ? 'selected' : ''}" 
                                 onclick="updateRole(${user.id}, 'user', this)">
                                USER
                            </div>
                            <div class="role-option ${user.web_role === 'admin' ? 'selected' : ''}" 
                                 onclick="updateRole(${user.id}, 'admin', this)">
                                ADMIN
                            </div>
                        </div>
                    </div>
                </td>
                <td>${user.username}</td>
                <td>${user.email}</td>
                <td>${new Date(user.created_at).toLocaleDateString()}</td>
                <td>
                    <button class="action-btn-edit-btn" onclick="editUserDocumentAccess(${user.id}, event)">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="action-btn-delete-btn" onclick="deleteUser(${user.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
        tbody.innerHTML += row;
    });
}

// Modify the existing openUserControlPanel function
function openUserControlPanel() {
    document.getElementById("UserControlPanel").style.display = "block";
    
    fetch('/admin/users')
        .then(response => response.json())
        .then(users => {
            allUsers = users; // Store users in global variable
            updateUserTable(users);
        })
        .catch(error => {
            console.error('Error loading users:', error);
            Swal.fire({
                title: 'Error!',
                text: 'Failed to load user data.',
                icon: 'error',
                confirmButtonColor: '#3085d6'
            });
        });
}

function closeUserControlPanel() {
    document.getElementById("UserControlPanel").style.display = "none";
    document.querySelector('.overlay').style.display = 'none'; // Hide the overlay

}
