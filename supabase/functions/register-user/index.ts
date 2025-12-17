import { serve } from "https://deno.land/std@0.190.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.39.3";
import { Resend } from "https://esm.sh/resend@4.0.0";

const resend = new Resend(Deno.env.get("RESEND_API_KEY"));

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
};

interface RegistrationData {
  firstName: string;
  lastName: string;
  email: string;
  country: string;
  phone?: string;
  address?: string;
  preferences: string[];
  frequency: "daily" | "weekly" | "monthly";
}

const handler = async (req: Request): Promise<Response> => {
  // Handle CORS preflight requests
  if (req.method === "OPTIONS") {
    return new Response(null, { headers: corsHeaders });
  }

  try {
    const data: RegistrationData = await req.json();

    // Validate required fields
    if (!data.firstName || !data.lastName || !data.email || !data.country || 
        !data.preferences || !data.frequency) {
      return new Response(
        JSON.stringify({ message: "Missing required fields" }),
        { status: 400, headers: { ...corsHeaders, "Content-Type": "application/json" } }
      );
    }

    // Create Supabase client
    const supabaseUrl = Deno.env.get("SUPABASE_URL")!;
    const supabaseKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
    const supabase = createClient(supabaseUrl, supabaseKey);

    // Save to database
    const { error: dbError } = await supabase
      .from("registrations")
      .insert({
        first_name: data.firstName,
        last_name: data.lastName,
        email: data.email,
        country: data.country,
        phone: data.phone || null,
        address: data.address || null,
        preferences: data.preferences,
        frequency: data.frequency.toLowerCase(),
      });

    if (dbError) {
      console.error("Database error:", dbError);
      
      // Check for unique constraint violation (duplicate email)
      if (dbError.code === "23505") {
        return new Response(
          JSON.stringify({ message: "This email is already registered" }),
          { status: 400, headers: { ...corsHeaders, "Content-Type": "application/json" } }
        );
      }
      
      throw dbError;
    }

    console.log("User saved to database:", data.email);

    // Send confirmation email with professional styling
    const emailHtml = `
      <!DOCTYPE html>
      <html>
        <head>
          <meta charset="utf-8">
          <meta name="viewport" content="width=device-width, initial-scale=1.0">
          <style>
            body { margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f5f5; }
            .container { max-width: 600px; margin: 0 auto; background-color: #ffffff; }
            .header { background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%); padding: 40px 30px; text-align: center; }
            .header h1 { color: #ffffff; margin: 0; font-size: 28px; font-weight: 600; }
            .content { padding: 40px 30px; }
            .welcome-text { font-size: 18px; color: #1e293b; margin-bottom: 20px; line-height: 1.6; }
            .section-title { font-size: 16px; font-weight: 600; color: #334155; margin-top: 30px; margin-bottom: 15px; }
            .preferences-box { background-color: #f8fafc; border-left: 4px solid #0284c7; padding: 20px; border-radius: 4px; margin: 20px 0; }
            .preference-item { display: flex; align-items: center; padding: 8px 0; color: #475569; font-size: 15px; }
            .preference-item::before { content: '✓'; color: #0284c7; font-weight: bold; margin-right: 10px; font-size: 18px; }
            .frequency-badge { display: inline-block; background-color: #0284c7; color: #ffffff; padding: 8px 16px; border-radius: 20px; font-size: 14px; font-weight: 500; margin-top: 10px; }
            .footer { background-color: #f8fafc; padding: 30px; text-align: center; color: #64748b; font-size: 14px; border-top: 1px solid #e2e8f0; }
            .footer-text { margin: 5px 0; }
            .divider { height: 1px; background-color: #e2e8f0; margin: 30px 0; }
          </style>
        </head>
        <body>
          <div class="container">
            <div class="header">
              <h1>🌍 Refugee Opportunities</h1>
            </div>
            <div class="content">
              <p class="welcome-text">
                Dear <strong>${data.firstName} ${data.lastName}</strong>,
              </p>
              <p class="welcome-text">
                Thank you for registering with Refugee Opportunities! We're committed to connecting you with life-changing opportunities including jobs, scholarships, training programs, and more.
              </p>
              
              <div class="divider"></div>
              
              <p class="section-title">📋 Your Selected Opportunities</p>
              <div class="preferences-box">
                ${data.preferences.map(pref => `<div class="preference-item">${pref.charAt(0).toUpperCase() + pref.slice(1)}</div>`).join('')}
              </div>
              
              <p class="section-title">📧 Email Frequency</p>
              <span class="frequency-badge">${data.frequency.charAt(0).toUpperCase() + data.frequency.slice(1)} Updates</span>
              
              <div class="divider"></div>
              
              <p class="welcome-text">
                We'll send you personalized opportunities matching your preferences directly to your inbox. Keep an eye out for our emails!
              </p>
            </div>
            <div class="footer">
              <p class="footer-text"><strong>Refugee Opportunities Team</strong></p>
              <p class="footer-text">Connecting refugees with opportunities worldwide</p>
              <p class="footer-text" style="margin-top: 15px; font-size: 12px;">
                You're receiving this email because you registered at our platform.
              </p>
            </div>
          </div>
        </body>
      </html>
    `;

    const emailResponse = await resend.emails.send({
      from: "Refugee Opportunities <onboarding@resend.dev>",
      to: [data.email],
      subject: "Your Refugee Opportunity Subscription",
      html: emailHtml,
    });

    console.log("Email sent successfully:", emailResponse);

    return new Response(
      JSON.stringify({
        message: "Registration successful",
        email: data.email,
      }),
      {
        status: 201,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      }
    );
  } catch (error: any) {
    console.error("Error in register-user function:", error);
    return new Response(
      JSON.stringify({ 
        message: "An error occurred during registration. Please try again.",
        error: error.message 
      }),
      {
        status: 500,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      }
    );
  }
};

serve(handler);
