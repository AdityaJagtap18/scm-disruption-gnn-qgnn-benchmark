package com.scmplatform.app.project;

import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.security.AuthenticatedUser;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/projects")
public class ProjectController {

    private static final Set<String> ALLOWED_MEMBER_ROLES = Set.of("editor", "viewer");

    private final ProjectRepository projectRepository;
    private final ProjectMemberRepository projectMemberRepository;
    private final ProjectAccessService projectAccessService;
    private final UserRepository userRepository;

    public ProjectController(ProjectRepository projectRepository,
                              ProjectMemberRepository projectMemberRepository,
                              ProjectAccessService projectAccessService,
                              UserRepository userRepository) {
        this.projectRepository = projectRepository;
        this.projectMemberRepository = projectMemberRepository;
        this.projectAccessService = projectAccessService;
        this.userRepository = userRepository;
    }

    public record CreateProjectRequest(@NotBlank String name, String description) {}
    public record AddMemberRequest(@Email @NotBlank String email, String role) {}
    public record ProjectResponse(String id, String name, String description, String ownerId, boolean owned,
                                   String myRole, Instant createdAt, Instant updatedAt) {}
    public record MemberResponse(String userId, String email, String displayName, String role) {
        static MemberResponse from(ProjectMember m) {
            return new MemberResponse(m.getUser().getId().toString(), m.getUser().getEmail(),
                    m.getUser().getDisplayName(), m.getRole());
        }
    }

    /** "owner", or the caller's project_members.role ("editor"/"viewer") -- assumes access was already checked. */
    private String myRole(Project project, UUID requesterId) {
        if (project.getOwner().getId().equals(requesterId)) {
            return "owner";
        }
        return projectMemberRepository.findByProjectIdAndUserId(project.getId(), requesterId)
                .map(ProjectMember::getRole)
                .orElse(null);
    }

    private ProjectResponse toResponse(Project p, UUID requesterId) {
        boolean owned = p.getOwner().getId().equals(requesterId);
        return new ProjectResponse(p.getId().toString(), p.getName(), p.getDescription(),
                p.getOwner().getId().toString(), owned, myRole(p, requesterId), p.getCreatedAt(), p.getUpdatedAt());
    }

    @GetMapping
    public List<ProjectResponse> list(@AuthenticationPrincipal AuthenticatedUser principal) {
        return projectRepository.findAccessibleByUserId(principal.id()).stream()
                .map(p -> toResponse(p, principal.id())).toList();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ProjectResponse create(@AuthenticationPrincipal AuthenticatedUser principal,
                                   @Valid @RequestBody CreateProjectRequest request) {
        User owner = userRepository.findById(principal.id())
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
        Project project = new Project();
        project.setName(request.name());
        project.setDescription(request.description());
        project.setOwner(owner);
        return toResponse(projectRepository.save(project), principal.id());
    }

    @GetMapping("/{id}")
    public ProjectResponse get(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID id) {
        Project project = projectAccessService.requireAccess(id, principal.id());
        return toResponse(project, principal.id());
    }

    @GetMapping("/{id}/members")
    @Transactional(readOnly = true)
    public List<MemberResponse> listMembers(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID id) {
        projectAccessService.requireAccess(id, principal.id());
        return projectMemberRepository.findByProjectId(id).stream().map(MemberResponse::from).toList();
    }

    @PostMapping("/{id}/members")
    @ResponseStatus(HttpStatus.CREATED)
    public MemberResponse addMember(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID id,
                                     @Valid @RequestBody AddMemberRequest request) {
        Project project = projectAccessService.requireOwner(id, principal.id());
        User user = userRepository.findByEmail(request.email())
                .orElseThrow(() -> new ResourceNotFoundException("No user with email " + request.email()));
        if (user.getId().equals(project.getOwner().getId())) {
            throw new IllegalArgumentException("The owner already has access to this project");
        }
        if (projectMemberRepository.existsByProjectIdAndUserId(id, user.getId())) {
            throw new IllegalArgumentException(request.email() + " is already a member of this project");
        }
        String role = request.role() == null || request.role().isBlank() ? "editor" : request.role().toLowerCase();
        if (!ALLOWED_MEMBER_ROLES.contains(role)) {
            throw new IllegalArgumentException("Unknown role '" + role + "'. Allowed: " + ALLOWED_MEMBER_ROLES);
        }
        ProjectMember member = new ProjectMember();
        member.setProject(project);
        member.setUser(user);
        member.setRole(role);
        return MemberResponse.from(projectMemberRepository.save(member));
    }

    @DeleteMapping("/{id}/members/{userId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void removeMember(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID id,
                              @PathVariable UUID userId) {
        projectAccessService.requireOwner(id, principal.id());
        projectMemberRepository.deleteById(new ProjectMemberId(id, userId));
    }
}
