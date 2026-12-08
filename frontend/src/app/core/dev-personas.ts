/**
 * The four seeded dev accounts (V2__dev_seed_users.sql, password
 * devpassword123 for all). Shared between the login page's quick
 * sign-in buttons and the project-sharing "invite" dropdown so both
 * stay in sync with the actual seed data.
 */
export interface DevPersona {
  label: string;
  email: string;
}

export const DEV_PERSONAS: DevPersona[] = [
  { label: 'Data Engineer', email: 'data.engineer@dev.local' },
  { label: 'Data Scientist', email: 'data.scientist@dev.local' },
  { label: 'Quantum Engineer', email: 'quantum.engineer@dev.local' },
  { label: 'Supply Chain SME', email: 'sme@dev.local' },
];
