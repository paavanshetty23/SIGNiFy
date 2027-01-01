const VARIANTS = { primary: 'btn-primary', secondary: 'btn-secondary', accent: 'btn-accent' };
const SIZES = { sm: '!px-3.5 !py-1.5', md: '', lg: 'text-lg', xl: 'text-xl' };

export default function Button({ children, variant = 'primary', size = 'md', className = '', ...props }) {
  return (
    <button type="button" className={`btn ${VARIANTS[variant]} ${SIZES[size]} ${className}`} {...props}>
      {children}
    </button>
  );
}
