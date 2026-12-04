package com.scmplatform.app.project;

import com.scmplatform.app.user.User;
import jakarta.persistence.*;

/**
 * Maps the `project_members` table (present since V1__core_schema.sql but
 * unread until now -- ProjectController used to authorize by owner_id
 * only, see docs/implementation/KNOWN_LIMITATIONS.md). A row here grants
 * a non-owner user the same read/write access to the project as the
 * owner has (generate datasets, train models, promote/rollback models,
 * view explainability rules); only the owner can manage membership
 * (add/remove rows) or the project itself. `role` is informational today
 * (e.g. "editor") -- no finer-grained (e.g. read-only) enforcement yet.
 */
@Entity
@Table(name = "project_members")
@IdClass(ProjectMemberId.class)
public class ProjectMember {

    @Id
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "project_id")
    private Project project;

    @Id
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id")
    private User user;

    @Column(nullable = false)
    private String role;

    public Project getProject() { return project; }
    public void setProject(Project project) { this.project = project; }
    public User getUser() { return user; }
    public void setUser(User user) { this.user = user; }
    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }
}
